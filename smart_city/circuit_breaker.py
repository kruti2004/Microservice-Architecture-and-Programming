import time
import threading
from enum import Enum

class CircuitState(Enum):
    CLOSED = "CLOSED"        # Normal — requests flow through
    OPEN = "OPEN"            # Tripped — requests blocked immediately
    HALF_OPEN = "HALF_OPEN"  # Testing — one probe request allowed

class CircuitBreaker:
    """
    Circuit Breaker for gRPC calls in Smart City FastAPI service.

    States:
      CLOSED    → Normal operation. Failures are counted.
      OPEN      → gRPC is down. All calls fail fast (no waiting).
      HALF_OPEN → Recovery test. One request let through to probe gRPC.

    Config:
      failure_threshold  : failures before tripping to OPEN (default 3)
      recovery_timeout   : seconds to wait before entering HALF_OPEN (default 30)
      success_threshold  : successes in HALF_OPEN needed to go back to CLOSED (default 2)
    """

    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: int = 30,
        success_threshold: int = 2,
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    @property
    def state(self) -> CircuitState:
        with self._lock:
            self._maybe_attempt_reset()
            return self._state

    def call(self, func, *args, **kwargs):
        """
        Execute `func(*args, **kwargs)` through the circuit breaker.
        Raises RuntimeError immediately if the circuit is OPEN.
        """
        with self._lock:
            self._maybe_attempt_reset()

            if self._state == CircuitState.OPEN:
                elapsed = time.time() - self._last_failure_time
                wait = max(0, self.recovery_timeout - elapsed)
                raise RuntimeError(
                    f"Circuit OPEN — gRPC service unavailable. "
                    f"Retry in {wait:.0f}s."
                )

        # Attempt the call (outside lock so other threads aren't blocked)
        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as exc:
            self._on_failure()
            raise exc

    def status(self) -> dict:
        """Return a dict suitable for a /health or /circuit-status endpoint."""
        with self._lock:
            self._maybe_attempt_reset()
            return {
                "state": self._state.value,
                "failure_count": self._failure_count,
                "failure_threshold": self.failure_threshold,
                "success_count": self._success_count,
                "success_threshold": self.success_threshold,
                "recovery_timeout_seconds": self.recovery_timeout,
                "seconds_since_last_failure": (
                    round(time.time() - self._last_failure_time, 1)
                    if self._last_failure_time else None
                ),
            }

    # ------------------------------------------------------------------ #
    #  Internal helpers  (must be called with self._lock held)            #
    # ------------------------------------------------------------------ #

    def _maybe_attempt_reset(self):
        """Transition OPEN → HALF_OPEN when the recovery window has elapsed."""
        if (
            self._state == CircuitState.OPEN
            and self._last_failure_time is not None
            and (time.time() - self._last_failure_time) >= self.recovery_timeout
        ):
            print("⚡ Circuit HALF-OPEN — probing gRPC service...")
            self._state = CircuitState.HALF_OPEN
            self._success_count = 0

    def _on_success(self):
        with self._lock:
            if self._state == CircuitState.HALF_OPEN:
                self._success_count += 1
                print(f"✅ Circuit probe success {self._success_count}/{self.success_threshold}")
                if self._success_count >= self.success_threshold:
                    self._reset()
            elif self._state == CircuitState.CLOSED:
                # Reset failure counter on any success
                self._failure_count = 0

    def _on_failure(self):
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            print(f"❌ Circuit failure {self._failure_count}/{self.failure_threshold}")

            if self._state == CircuitState.HALF_OPEN:
                # Probe failed — go back to OPEN
                print("⚡ Circuit back to OPEN (probe failed)")
                self._state = CircuitState.OPEN
                self._success_count = 0

            elif (
                self._state == CircuitState.CLOSED
                and self._failure_count >= self.failure_threshold
            ):
                print("🔴 Circuit OPEN — gRPC service appears down!")
                self._state = CircuitState.OPEN

    def _reset(self):
        """Fully restore to healthy CLOSED state."""
        print("🟢 Circuit CLOSED — gRPC service recovered!")
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time = None
