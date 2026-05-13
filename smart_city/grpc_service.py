from concurrent import futures
import grpc
import smart_city_pb2
import smart_city_pb2_grpc
from pymongo import MongoClient
import os

# MongoDB connection
from concurrent import futures
import grpc
import smart_city_pb2
import smart_city_pb2_grpc
from pymongo import MongoClient
import os

# MongoDB connection
MONGO_HOST = os.getenv("MONGO_HOST", "localhost")
client = MongoClient(f"mongodb://{MONGO_HOST}:27017/")
db = client["smart_city"]
collection = db["devices"]

print("🍃  Connecting to MongoDB at:", MONGO_HOST)
print("✅  MongoDB connected successfully!")

class SmartCityServicer(smart_city_pb2_grpc.SmartCityServiceServicer):

    def AddDevice(self, request, context):
        # Check if device already exists
        if collection.find_one({"device_id": request.device_id}):
            print(f"⚠️  Device already exists: {request.device_id}")
            return smart_city_pb2.DeviceReply(message="Device ID already exists.")

        # Save to MongoDB
        collection.insert_one({
            "device_id": request.device_id,
            "name": request.name,
            "location": request.location,
            "status": request.status
        })
        print(f"\n✅ DEVICE ADDED TO MONGODB:")
        print(f"   ID       : {request.device_id}")
        print(f"   Name     : {request.name}")
        print(f"   Location : {request.location}")
        print(f"   Status   : {request.status}")
        return smart_city_pb2.DeviceReply(message=f"Device '{request.name}' added successfully.")

    def GetDevices(self, request, context):
        # Read from MongoDB
        devices = list(collection.find({}, {"_id": 0}))
        print(f"\n📋 GET ALL DEVICES FROM MONGODB:")
        if not devices:
            print("   No devices found.")
        for d in devices:
            print(f"   → {d['device_id']} | {d['name']} | {d['location']} | {d['status']}")
        device_list = [
            smart_city_pb2.DeviceRequest(
                device_id=d["device_id"],
                name=d["name"],
                location=d["location"],
                status=d["status"]
            ) for d in devices
        ]
        return smart_city_pb2.DeviceList(devices=device_list)

    def UpdateDevice(self, request, context):
        # Update in MongoDB
        result = collection.update_one(
            {"device_id": request.device_id},
            {"$set": {
                "name": request.name,
                "location": request.location,
                "status": request.status
            }}
        )
        if result.matched_count == 0:
            print(f"⚠️  Device not found: {request.device_id}")
            return smart_city_pb2.DeviceReply(message="Device not found.")
        print(f"\n✏️  DEVICE UPDATED IN MONGODB:")
        print(f"   ID       : {request.device_id}")
        print(f"   Name     : {request.name}")
        print(f"   Location : {request.location}")
        print(f"   Status   : {request.status}")
        return smart_city_pb2.DeviceReply(message=f"Device '{request.device_id}' updated successfully.")

    def DeleteDevice(self, request, context):
        # Delete from MongoDB
        result = collection.delete_one({"device_id": request.device_id})
        if result.deleted_count == 0:
            print(f"⚠️  Device not found: {request.device_id}")
            return smart_city_pb2.DeviceReply(message="Device not found.")
        print(f"\n🗑️  DEVICE DELETED FROM MONGODB:")
        print(f"   ID       : {request.device_id}")
        return smart_city_pb2.DeviceReply(message=f"Device '{request.device_id}' deleted successfully.")

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    smart_city_pb2_grpc.add_SmartCityServiceServicer_to_server(SmartCityServicer(), server)
    server.add_insecure_port('[::]:50051')
    server.start()
    print("\n🏙️  Smart City gRPC Server started on port 50051")
    print("🍃  Connected to MongoDB!")
    print("⏳  Waiting for requests...\n")
    server.wait_for_termination()

if __name__ == '__main__':
    serve()