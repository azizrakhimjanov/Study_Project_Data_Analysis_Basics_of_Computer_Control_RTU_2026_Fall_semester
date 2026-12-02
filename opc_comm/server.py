"""Run a local OPC UA server that exposes the production-line tags for testing."""
import asyncio
from asyncua import Server, ua
import config

TAGS = {"Cnt_Total": 0, "Cnt_Good": 0, "Cnt_Defect": 0, "Last_Label": "-", "Last_Conf": 0.0, "Conveyor_Run": False, "Reject_Cmd": False}

async def build_server(endpoint=None):
    server = Server()
    await server.init()
    server.set_endpoint(endpoint or config.OPC_ENDPOINT)
    idx = await server.register_namespace(config.OPC_NAMESPACE_URI)          # namespace index (the 'ns=' in node ids)
    line = await server.nodes.objects.add_object(idx, "Line")               # a folder-like object holding our variables
    for name, initial in TAGS.items():
        var = await line.add_variable(ua.NodeId(name, idx), name, initial)  # NodeId 'ns=<idx>;s=<name>'
        await var.set_writable()                                            # clients may write (like a PLC 'writable' tag)
    return server

async def main():
    server = await build_server()
    async with server:
        print("Mock PLC OPC UA server running at", config.OPC_ENDPOINT, "- Ctrl+C to stop")
        while True:
            await asyncio.sleep(1)

if __name__ == "__main__":
    asyncio.run(main())
