# Generated gRPC client/server bindings for missions.proto.
import grpc
import missions_pb2 as missions__pb2


class MissionsServiceStub:
    def __init__(self, channel):
        self.GetMissions = channel.unary_unary(
            '/missions.MissionsService/GetMissions',
            request_serializer=missions__pb2.Empty.SerializeToString,
            response_deserializer=missions__pb2.MissionList.FromString
        )
        self.GetMission = channel.unary_unary(
            '/missions.MissionsService/GetMission',
            request_serializer=missions__pb2.MissionRequest.SerializeToString,
            response_deserializer=missions__pb2.MissionResponse.FromString
        )
        self.CreateMission = channel.unary_unary(
            '/missions.MissionsService/CreateMission',
            request_serializer=missions__pb2.CreateMissionRequest.SerializeToString,
            response_deserializer=missions__pb2.MissionResponse.FromString
        )


class MissionsServiceServicer:
    def GetMissions(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details('Method not implemented')
        return missions__pb2.MissionList()

    def GetMission(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details('Method not implemented')
        return missions__pb2.MissionResponse()

    def CreateMission(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details('Method not implemented')
        return missions__pb2.MissionResponse()


def add_MissionsServiceServicer_to_server(servicer, server):
    handlers = {
        'GetMissions': grpc.unary_unary_rpc_method_handler(
            servicer.GetMissions,
            request_deserializer=missions__pb2.Empty.FromString,
            response_serializer=missions__pb2.MissionList.SerializeToString
        ),
        'GetMission': grpc.unary_unary_rpc_method_handler(
            servicer.GetMission,
            request_deserializer=missions__pb2.MissionRequest.FromString,
            response_serializer=missions__pb2.MissionResponse.SerializeToString
        ),
        'CreateMission': grpc.unary_unary_rpc_method_handler(
            servicer.CreateMission,
            request_deserializer=missions__pb2.CreateMissionRequest.FromString,
            response_serializer=missions__pb2.MissionResponse.SerializeToString
        )
    }
    server.add_generic_rpc_handlers((
        grpc.method_handlers_generic_handler('missions.MissionsService', handlers),
    ))
