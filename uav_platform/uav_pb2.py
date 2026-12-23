# Generated from protobufs/uav.proto. Do not edit manually.
from google.protobuf import descriptor_pool as _descriptor_pool
from google.protobuf.internal import builder as _builder

DESCRIPTOR = _descriptor_pool.Default().AddSerializedFile(b'\n\tuav.proto\x12\x03uav"\x07\n\x05Empty"\x1c\n\nUAVRequest\x12\x0e\n\x06uav_id\x18\x01 \x01(\t"Z\n\x10CreateUAVRequest\x12\n\n\x02id\x18\x01 \x01(\t\x12\r\n\x05model\x18\x02 \x01(\t\x12\x0e\n\x06status\x18\x03 \x01(\t\x12\x1b\n\x13max_flight_time_min\x18\x04 \x01(\x05"U\n\x0bUAVResponse\x12\n\n\x02id\x18\x01 \x01(\t\x12\r\n\x05model\x18\x02 \x01(\t\x12\x0e\n\x06status\x18\x03 \x01(\t\x12\x1b\n\x13max_flight_time_min\x18\x04 \x01(\x05")\n\x07UAVList\x12\x1e\n\x04uavs\x18\x01 \x03(\x0b2\x10.uav.UAVResponse2\x94\x01\n\nUAVService\x12#\n\x07GetUAVs\x12\n.uav.Empty\x1a\x0c.uav.UAVList\x12+\n\x06GetUAV\x12\x0f.uav.UAVRequest\x1a\x10.uav.UAVResponse\x124\n\tCreateUAV\x12\x15.uav.CreateUAVRequest\x1a\x10.uav.UAVResponseb\x06proto3')
_builder.BuildMessageAndEnumDescriptors(DESCRIPTOR, globals())
_builder.BuildTopDescriptorsAndMessages(DESCRIPTOR, 'uav_pb2', globals())
