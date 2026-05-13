# from fastapi import FastAPI
# from pydantic import BaseModel
# import grpc
# import os
# import smart_city_pb2
# import smart_city_pb2_grpc

# app = FastAPI(title="Smart City Management API")

# # ✅ This reads GRPC_HOST from docker-compose environment
# def get_stub():
#     grpc_host = os.getenv("GRPC_HOST", "localhost")
#     channel = grpc.insecure_channel(f'{grpc_host}:50051')
#     return smart_city_pb2_grpc.SmartCityServiceStub(channel)

# class Device(BaseModel):
#     device_id: str
#     name: str
#     location: str
#     status: str

# class DeleteBody(BaseModel):
#     device_id: str

# # POST - Add a device
# @app.post("/devices")
# def add_device(device: Device):
#     stub = get_stub()
#     response = stub.AddDevice(smart_city_pb2.DeviceRequest(
#         device_id=device.device_id,
#         name=device.name,
#         location=device.location,
#         status=device.status
#     ))
#     return {"message": response.message}

# # GET - Get all devices
# @app.get("/devices")
# def get_devices():
#     stub = get_stub()
#     response = stub.GetDevices(smart_city_pb2.Empty())
#     return {"devices": [
#         {
#             "device_id": d.device_id,
#             "name": d.name,
#             "location": d.location,
#             "status": d.status
#         }
#         for d in response.devices
#     ]}

# # PUT - Update a device
# @app.put("/devices")
# def update_device(device: Device):
#     stub = get_stub()
#     response = stub.UpdateDevice(smart_city_pb2.DeviceRequest(
#         device_id=device.device_id,
#         name=device.name,
#         location=device.location,
#         status=device.status
#     ))
#     return {"message": response.message}

# # DELETE - Remove a device
# @app.delete("/devices")
# def delete_device(body: DeleteBody):
#     stub = get_stub()
#     response = stub.DeleteDevice(smart_city_pb2.DeleteRequest(
#         device_id=body.device_id
#     ))
#     return {"message": response.message}




from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import grpc
import os
import pybreaker
import smart_city_pb2
import smart_city_pb2_grpc

app = FastAPI(title="Smart City Management API")

# ✅ Circuit Breaker setup
# fail_max = open circuit after 3 failures
# reset_timeout = try again after 30 seconds
circuit_breaker = pybreaker.CircuitBreaker(
    fail_max=3,
    reset_timeout=30,
    name="SmartCityGRPC"
)

def get_stub():
    grpc_host = os.getenv("GRPC_HOST", "localhost")
    channel = grpc.insecure_channel(f'{grpc_host}:50051')
    return smart_city_pb2_grpc.SmartCityServiceStub(channel)

class Device(BaseModel):
    device_id: str
    name: str
    location: str
    status: str

class DeleteBody(BaseModel):
    device_id: str

# ✅ Circuit Breaker wrapper functions
@circuit_breaker
def cb_add_device(device):
    stub = get_stub()
    return stub.AddDevice(smart_city_pb2.DeviceRequest(
        device_id=device.device_id,
        name=device.name,
        location=device.location,
        status=device.status
    ))

@circuit_breaker
def cb_get_devices():
    stub = get_stub()
    return stub.GetDevices(smart_city_pb2.Empty())

@circuit_breaker
def cb_update_device(device):
    stub = get_stub()
    return stub.UpdateDevice(smart_city_pb2.DeviceRequest(
        device_id=device.device_id,
        name=device.name,
        location=device.location,
        status=device.status
    ))

@circuit_breaker
def cb_delete_device(body):
    stub = get_stub()
    return stub.DeleteDevice(smart_city_pb2.DeleteRequest(
        device_id=body.device_id
    ))

# ✅ Circuit Breaker status endpoint
@app.get("/circuit-breaker/status")
def circuit_breaker_status():
    return {
        "name": "SmartCityGRPC",
        "state": str(circuit_breaker.current_state),
        "fail_count": circuit_breaker.fail_counter,
        "fail_max": 3,
        "reset_timeout_seconds": 30
    }

# POST - Add a device
@app.post("/devices")
def add_device(device: Device):
    try:
        response = cb_add_device(device)
        print(f"\n✅ Circuit Breaker State: {circuit_breaker.current_state}")
        return {"message": response.message}
    except pybreaker.CircuitBreakerError:
        print("🔴 Circuit Breaker OPEN! gRPC service unavailable!")
        raise HTTPException(
            status_code=503,
            detail="🔴 Circuit Breaker OPEN! gRPC service is down. Try again later."
        )
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# GET - Get all devices
@app.get("/devices")
def get_devices():
    try:
        response = cb_get_devices()
        print(f"\n📋 Circuit Breaker State: {circuit_breaker.current_state}")
        return {"devices": [
            {
                "device_id": d.device_id,
                "name": d.name,
                "location": d.location,
                "status": d.status
            }
            for d in response.devices
        ]}
    except pybreaker.CircuitBreakerError:
        print("🔴 Circuit Breaker OPEN! gRPC service unavailable!")
        raise HTTPException(
            status_code=503,
            detail="🔴 Circuit Breaker OPEN! gRPC service is down. Try again later."
        )
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# PUT - Update a device
@app.put("/devices")
def update_device(device: Device):
    try:
        response = cb_update_device(device)
        print(f"\n✏️  Circuit Breaker State: {circuit_breaker.current_state}")
        return {"message": response.message}
    except pybreaker.CircuitBreakerError:
        print("🔴 Circuit Breaker OPEN! gRPC service unavailable!")
        raise HTTPException(
            status_code=503,
            detail="🔴 Circuit Breaker OPEN! gRPC service is down. Try again later."
        )
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# DELETE - Remove a device
@app.delete("/devices")
def delete_device(body: DeleteBody):
    try:
        response = cb_delete_device(body)
        print(f"\n🗑️  Circuit Breaker State: {circuit_breaker.current_state}")
        return {"message": response.message}
    except pybreaker.CircuitBreakerError:
        print("🔴 Circuit Breaker OPEN! gRPC service unavailable!")
        raise HTTPException(
            status_code=503,
            detail="🔴 Circuit Breaker OPEN! gRPC service is down. Try again later."
        )
    except Exception as e:
        print(f"❌ Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))