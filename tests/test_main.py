import subprocess
import sys
from concurrent import futures

import grpc
import pytest
from git import Repo
from typer.testing import CliRunner

from cli.main import app

runner = CliRunner()

PROTO = """
syntax = "proto3";
package demo;
import "google/protobuf/struct.proto";
import "google/protobuf/empty.proto";

enum Kind { UNKNOWN = 0; BIG = 5; }
message Item {
  int64 id = 1;
  string name = 2;
  repeated string tags = 3;
  map<string, int32> counts = 4;
  Kind kind = 5;
  google.protobuf.Value any = 6;
}
message ListRequest { google.protobuf.Struct filters = 1; int32 limit = 2; }
message ListReply { repeated Item data = 1; int32 count = 2; google.protobuf.Struct extra = 3; }
service DemoService {
  rpc ListItems (ListRequest) returns (ListReply) {}
  rpc Ping (google.protobuf.Empty) returns (ListReply) {}
}
"""

CLIENT = """
import asyncio, datetime, sys
from clients import DemoClient, AsyncDemoClient
from clients import _config
_config.GRPC_ADDRESS['host'], _config.GRPC_ADDRESS['port'] = '127.0.0.1', sys.argv[1]

client = DemoClient()
request = client.s.ListRequest(limit=3, filters={'day': datetime.date(2024, 1, 2), 'n': 2})

def check(reply):
    assert reply.count == 3
    assert reply.data[0].id == 2 ** 40
    assert reply.data[0].tags == ['x']
    assert reply.data[0].counts == {'a': 1}
    assert reply.extra == {'day': '2024-01-02', 'n': 2}, reply.extra

check(client.list_items(request))
check(asyncio.run(AsyncDemoClient().list_items(request)))
assert client.ping().count == 0
assert client.s.Item.Kind.BIG == 5
"""


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A project with sibling `proto` repository (and its remote)"""
    remote = tmp_path / 'remote'
    (remote / 'demo').mkdir(parents=True)
    (remote / 'demo' / 'demo.proto').write_text(PROTO)
    repo = Repo.init(remote, initial_branch='master')
    with repo.config_writer() as config:
        config.set_value('user', 'name', 'test')
        config.set_value('user', 'email', 'test@example.com')
        config.set_value('commit', 'gpgsign', 'false')
    repo.git.add('.')
    repo.git.commit('-m', 'init')
    Repo.clone_from(str(remote), tmp_path / 'proto')

    project = tmp_path / 'service'
    project.mkdir()
    monkeypatch.chdir(project)
    return project


def test_add_and_call(project):
    result = runner.invoke(app, ['add', 'demo'])
    assert result.exit_code == 0, result.output

    code = project / 'clients' / 'intermediates'
    assert (code / 'demo_schema.py').stat().st_size > 0

    server_code = f"""
import grpc, sys
from concurrent import futures
sys.path.insert(0, {str(code)!r})
import demo_pb2 as pb2
try:
    import demo_pb2_grpc as pb2_grpc
except ImportError:
    from clients.intermediates import demo_pb2 as pb2, demo_pb2_grpc as pb2_grpc

class Servicer(pb2_grpc.DemoServiceServicer):
    def ListItems(self, request, context):
        item = pb2.Item(id=2 ** 40, tags=['x'], counts={{'a': 1}})
        return pb2.ListReply(data=[item], count=request.limit, extra=request.filters)
    def Ping(self, request, context):
        return pb2.ListReply()

server = grpc.server(futures.ThreadPoolExecutor(2))
pb2_grpc.add_DemoServiceServicer_to_server(Servicer(), server)
print(server.add_insecure_port('127.0.0.1:0'), flush=True)
server.start()
server.wait_for_termination()
"""
    server = subprocess.Popen(
        [sys.executable, '-c', server_code],
        stdout=subprocess.PIPE, text=True, cwd=project,
    )
    try:
        port = server.stdout.readline().strip()
        result = subprocess.run(
            [sys.executable, '-c', CLIENT, port],
            cwd=project, capture_output=True, text=True,
        )
        assert result.returncode == 0, result.stderr
    finally:
        server.terminate()
        server.wait()


def test_build(project):
    protos = project / 'protos'
    protos.mkdir()
    (protos / 'demo.proto').write_text(PROTO)

    assert runner.invoke(app, ['build']).exit_code == 0
    for suffix in ('pb2.py', 'pb2.pyi', 'pb2_grpc.py'):
        assert (protos / f'demo_{suffix}').exists()
