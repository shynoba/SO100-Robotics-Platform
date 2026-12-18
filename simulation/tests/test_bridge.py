import asyncio,json,struct,unittest
from websockets.legacy.client import connect
from so100_sim.bridge import Bridge,PROTOCOL,CMD
from so100_sim.control import CommandBuffer,JOINTS,HOME
class BridgeTest(unittest.IsolatedAsyncioTestCase):
    async def test_roundtrip(self):
        commands=CommandBuffer(); bridge=Bridge(commands,0).start()
        try:
            bridge.update({f'{j}_target_deg':v for j,v in zip(JOINTS,HOME)})
            async with connect(f'ws://127.0.0.1:{bridge.port}',subprotocols=[PROTOCOL]) as ws:
                self.assertEqual(json.loads(await ws.recv())['op'],'serverInfo')
                self.assertEqual(json.loads(await ws.recv())['op'],'advertise')
                await ws.send(json.dumps({'op':'subscribe','subscriptions':[{'id':7,'channelId':1}]}))
                data=await asyncio.wait_for(ws.recv(),2); op,sid,ns=struct.unpack_from('<BIQ',data)
                self.assertEqual((op,sid),(1,7)); self.assertEqual(json.loads(data[13:])['base_target_deg'],0)
                await ws.send(json.dumps({'op':'advertise','channels':[{'id':8,'topic':CMD,'encoding':'json'}]}))
                await ws.send(struct.pack('<BI',1,8)+json.dumps({'position_deg':[15,-30,50,-10,20]}).encode())
                for _ in range(40):
                    if commands.snapshot()[1]: break
                    await asyncio.sleep(.025)
                self.assertEqual(commands.snapshot(),((15,-30,50,-10,20),1))
                await ws.send(struct.pack('<BI',1,8)+b'{"position_deg":[999,0,0,0,0]}')
                while True:
                    msg=await asyncio.wait_for(ws.recv(),2)
                    if isinstance(msg,str): break
                self.assertEqual(json.loads(msg)['level'],2)
                self.assertEqual(commands.snapshot()[1],1)
        finally: bridge.close()
