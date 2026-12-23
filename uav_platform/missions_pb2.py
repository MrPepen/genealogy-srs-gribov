# Generated from protobufs/missions.proto. Do not edit manually.
from google.protobuf import descriptor_pool as _descriptor_pool
from google.protobuf.internal import builder as _builder

DESCRIPTOR = _descriptor_pool.Default().AddSerializedFile(b'\n\x0emissions.proto\x12\x08missions"\x07\n\x05Empty"$\n\x0eMissionRequest\x12\x12\n\nmission_id\x18\x01 \x01(\t"K\n\x14CreateMissionRequest\x12\x0c\n\x04name\x18\x01 \x01(\t\x12\x0e\n\x06uav_id\x18\x02 \x01(\t\x12\x15\n\rsource_log_id\x18\x03 \x01(\t"v\n\x0fMissionResponse\x12\n\n\x02id\x18\x01 \x01(\t\x12\x0c\n\x04name\x18\x02 \x01(\t\x12\x0e\n\x06uav_id\x18\x03 \x01(\t\x12\x15\n\rsource_log_id\x18\x04 \x01(\t\x12\x0e\n\x06status\x18\x05 \x01(\t\x12\x12\n\ncreated_at\x18\x06 \x01(\t":\n\x0bMissionList\x12+\n\x08missions\x18\x01 \x03(\x0b2\x19.missions.MissionResponse2\xd7\x01\n\x0fMissionsService\x125\n\x0bGetMissions\x12\x0f.missions.Empty\x1a\x15.missions.MissionList\x12A\n\nGetMission\x12\x18.missions.MissionRequest\x1a\x19.missions.MissionResponse\x12J\n\rCreateMission\x12\x1e.missions.CreateMissionRequest\x1a\x19.missions.MissionResponseb\x06proto3')
_builder.BuildMessageAndEnumDescriptors(DESCRIPTOR, globals())
_builder.BuildTopDescriptorsAndMessages(DESCRIPTOR, 'missions_pb2', globals())
