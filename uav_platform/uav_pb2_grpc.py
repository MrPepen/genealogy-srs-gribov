# Generated gRPC client/server bindings for uav.proto.
import grpc
import uav_pb2 as uav__pb2


class UAVServiceStub:
    def __init__(self, channel):
        self.GetUAVs = channel.unary_unary(
            '/uav.UAVService/GetUAVs',
            request_serializer=uav__pb2.Empty.SerializeToString,
            response_deserializer=uav__pb2.UAVList.FromString
        )
        self.GetUAV = channel.unary_unary(
            '/uav.UAVService/GetUAV',
            request_serializer=uav__pb2.UAVRequest.SerializeToString,
            response_deserializer=uav__pb2.UAVResponse.FromString
        )
        self.CreateUAV = channel.unary_unary(
            '/uav.UAVService/CreateUAV',
            request_serializer=uav__pb2.CreateUAVRequest.SerializeToString,
            response_deserializer=uav__pb2.UAVResponse.FromString
        )


class UAVServiceServicer:
    def GetUAVs(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details('Method not implemented')
        return uav__pb2.UAVList()

    def GetUAV(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details('Method not implemented')
        return uav__pb2.UAVResponse()

    def CreateUAV(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details('Method not implemented')
        return uav__pb2.UAVResponse()


def add_UAVServiceServicer_to_server(servicer, server):
    handlers = {
        'GetUAVs': grpc.unary_unary_rpc_method_handler(
            servicer.GetUAVs,
            request_deserializer=uav__pb2.Empty.FromString,
            response_serializer=uav__pb2.UAVList.SerializeToString
        ),
        'GetUAV': grpc.unary_unary_rpc_method_handler(
            servicer.GetUAV,
            request_deserializer=uav__pb2.UAVRequest.FromString,
            response_serializer=uav__pb2.UAVResponse.SerializeToString
        ),
        'CreateUAV': grpc.unary_unary_rpc_method_handler(
            servicer.CreateUAV,
            request_deserializer=uav__pb2.CreateUAVRequest.FromString,
            response_serializer=uav__pb2.UAVResponse.SerializeToString
        )
    }
    server.add_generic_rpc_handlers((
        grpc.method_handlers_generic_handler('uav.UAVService', handlers),
    ))
