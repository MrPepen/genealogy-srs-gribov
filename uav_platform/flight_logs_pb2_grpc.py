# Generated gRPC client/server bindings for flight_logs.proto.
import grpc
import flight_logs_pb2 as flight_logs__pb2


class FlightLogsServiceStub:
    def __init__(self, channel):
        self.GetLogs = channel.unary_unary(
            '/flightlogs.FlightLogsService/GetLogs',
            request_serializer=flight_logs__pb2.Empty.SerializeToString,
            response_deserializer=flight_logs__pb2.FlightLogList.FromString
        )
        self.GetLog = channel.unary_unary(
            '/flightlogs.FlightLogsService/GetLog',
            request_serializer=flight_logs__pb2.FlightLogRequest.SerializeToString,
            response_deserializer=flight_logs__pb2.FlightLogResponse.FromString
        )
        self.CreateLog = channel.unary_unary(
            '/flightlogs.FlightLogsService/CreateLog',
            request_serializer=flight_logs__pb2.CreateFlightLogRequest.SerializeToString,
            response_deserializer=flight_logs__pb2.FlightLogResponse.FromString
        )


class FlightLogsServiceServicer:
    def GetLogs(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details('Method not implemented')
        return flight_logs__pb2.FlightLogList()

    def GetLog(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details('Method not implemented')
        return flight_logs__pb2.FlightLogResponse()

    def CreateLog(self, request, context):
        context.set_code(grpc.StatusCode.UNIMPLEMENTED)
        context.set_details('Method not implemented')
        return flight_logs__pb2.FlightLogResponse()


def add_FlightLogsServiceServicer_to_server(servicer, server):
    handlers = {
        'GetLogs': grpc.unary_unary_rpc_method_handler(
            servicer.GetLogs,
            request_deserializer=flight_logs__pb2.Empty.FromString,
            response_serializer=flight_logs__pb2.FlightLogList.SerializeToString
        ),
        'GetLog': grpc.unary_unary_rpc_method_handler(
            servicer.GetLog,
            request_deserializer=flight_logs__pb2.FlightLogRequest.FromString,
            response_serializer=flight_logs__pb2.FlightLogResponse.SerializeToString
        ),
        'CreateLog': grpc.unary_unary_rpc_method_handler(
            servicer.CreateLog,
            request_deserializer=flight_logs__pb2.CreateFlightLogRequest.FromString,
            response_serializer=flight_logs__pb2.FlightLogResponse.SerializeToString
        )
    }
    server.add_generic_rpc_handlers((
        grpc.method_handlers_generic_handler('flightlogs.FlightLogsService', handlers),
    ))
