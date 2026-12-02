"""OPC UA client used to exchange production data with the PLC."""
import asyncio
from asyncua import Client, ua
import config

# Update these node identifiers to match the namespace and tag names on the target PLC.
def node_id(name, ns=2):
    return f"ns={ns};s={name}"

class OpcBridge:
    def __init__(self, endpoint=None, ns=2):
        self.endpoint, self.ns = endpoint or config.OPC_ENDPOINT, ns

    async def write(self, values: dict):
        """Write a mapping of PLC tag names to their new values."""
        async with Client(self.endpoint) as c:
            for name, v in values.items():
                node = c.get_node(node_id(name, self.ns))
                dtype = await node.read_data_type_as_variant_type()         # send the value with the type the server expects
                await node.write_value(ua.DataValue(ua.Variant(v, dtype)))

    async def read(self, names):
        async with Client(self.endpoint) as c:
            return {n: await c.get_node(node_id(n, self.ns)).read_value() for n in names}

    # Provide synchronous wrappers for GUI code that does not use asyncio.
    def write_sync(self, values): return asyncio.run(self.write(values))
    def read_sync(self, names): return asyncio.run(self.read(names))

if __name__ == "__main__":
    b = OpcBridge()
    b.write_sync({"Last_Label": "defect", "Last_Conf": 0.93, "Cnt_Total": 1})
    print(b.read_sync(["Last_Label", "Last_Conf", "Cnt_Total"]))
