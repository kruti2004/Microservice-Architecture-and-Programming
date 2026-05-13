import grpc
import smart_city_pb2
import smart_city_pb2_grpc

def run():
    with grpc.insecure_channel('localhost:50051') as channel:
        stub = smart_city_pb2_grpc.SmartCityServiceStub(channel)

        # Add a device
        r = stub.AddDevice(smart_city_pb2.DeviceRequest(
            device_id="SC001",
            name="Traffic Sensor",
            location="MG Road, Surat",
            status="active"
        ))
        print("Add:", r.message)

        # Get all devices
        r = stub.GetDevices(smart_city_pb2.Empty())
        print("Devices:", [(d.name, d.location) for d in r.devices])

        # Update a device
        r = stub.UpdateDevice(smart_city_pb2.DeviceRequest(
            device_id="SC001",
            name="Traffic Sensor v2",
            location="Ring Road, Surat",
            status="maintenance"
        ))
        print("Update:", r.message)

        # Delete a device
        r = stub.DeleteDevice(smart_city_pb2.DeleteRequest(device_id="SC001"))
        print("Delete:", r.message)

if __name__ == '__main__':
    run()