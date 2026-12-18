"""Minimal local Foxglove WebSocket v1 bridge, JSON channels only."""
import asyncio, json, struct, time, threading
from websockets.legacy.server import serve
from websockets.exceptions import ConnectionClosed
from .control import JOINTS

PROTOCOL='foxglove.websocket.v1'
CMD='/so100/sim/command'
STATE='/so100/sim/state'
COMMAND_SCHEMA={'type':'object','properties':{'position_deg':{'type':'array','items':{'type':'number'},'minItems':5,'maxItems':5}},'required':['position_deg'],'additionalProperties':False}
STATE_SCHEMA={'type':'object','properties':{'sim_time_s':{'type':'number'},'mode':{'type':'string'},**{f'{j}_{k}':{'type':'number'} for j in JOINTS for k in ('target_deg','reference_deg','position_deg','velocity_deg_s','error_deg')},**{f'tool_{a}_m':{'type':'number'} for a in 'xyz'}}}

def channel(id,topic,name,schema):
    return {'id':id,'topic':topic,'encoding':'json','schemaName':name,'schema':json.dumps(schema)}
CHANNELS=[channel(1,STATE,'so100.SimState',STATE_SCHEMA),channel(2,CMD,'so100.JointCommand',COMMAND_SCHEMA)]

class Bridge:
    def __init__(self, commands, port=8765):
        self.commands=commands; self.port=port; self.lock=threading.Lock(); self.latest=None
        self.ready=threading.Event(); self.stop=threading.Event(); self.error=None
    def update(self,state):
        with self.lock: self.latest=state.copy()
    async def handler(self, ws):
        if ws.subprotocol != PROTOCOL:
            await ws.close(code=1002,reason='Foxglove v1 required'); return
        subs={}; publishers={}
        await ws.send(json.dumps({'op':'serverInfo','name':'SO100 simulation only','capabilities':['clientPublish'],'supportedEncodings':['json'],'metadata':{}}))
        await ws.send(json.dumps({'op':'advertise','channels':CHANNELS}))
        async def send_state():
            while True:
                with self.lock: state=self.latest
                if state is not None:
                    for sid,cid in list(subs.items()):
                        obj=state if cid==1 else {'position_deg':[state[f'{j}_target_deg'] for j in JOINTS]}
                        await ws.send(struct.pack('<BIQ',1,sid,time.time_ns())+json.dumps(obj,allow_nan=False).encode())
                await asyncio.sleep(.05)
        async def receive():
            async for msg in ws:
                try:
                    if isinstance(msg,str):
                        obj=json.loads(msg); op=obj.get('op')
                        if op=='subscribe':
                            for s in obj['subscriptions']:
                                sid,cid=s['id'],s['channelId']
                                if type(sid) is int and 0<=sid<2**32 and cid in (1,2) and sid not in subs and cid not in subs.values(): subs[sid]=cid
                        elif op=='unsubscribe':
                            for sid in obj['subscriptionIds']: subs.pop(sid,None)
                        elif op=='advertise':
                            for c in obj['channels']:
                                publishers[c['id']]=(c.get('topic'),c.get('encoding'))
                        elif op=='unadvertise':
                            for cid in obj['channelIds']: publishers.pop(cid,None)
                    elif len(msg)>=5 and msg[0]==1:
                        cid=struct.unpack_from('<I',msg,1)[0]
                        if publishers.get(cid)!=(CMD,'json'): raise ValueError('only JSON simulation command accepted')
                        self.commands.set(json.loads(msg[5:]))
                except (ValueError,TypeError,KeyError,AttributeError) as e:
                    await ws.send(json.dumps({'op':'status','level':2,'message':str(e)}))
        tasks=[asyncio.create_task(send_state()),asyncio.create_task(receive())]
        try: await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in tasks: task.cancel()
            await asyncio.gather(*tasks,return_exceptions=True)
    async def _run(self):
        async with serve(self.handler,'127.0.0.1',self.port,subprotocols=[PROTOCOL],max_size=65536) as server:
            self.port=server.sockets[0].getsockname()[1]; self.ready.set()
            while not self.stop.is_set(): await asyncio.sleep(.05)
    def start(self):
        def run():
            try: asyncio.run(self._run())
            except Exception as e: self.error=e; self.ready.set()
        self.thread=threading.Thread(target=run,daemon=True); self.thread.start()
        if not self.ready.wait(5): raise RuntimeError('bridge startup timed out')
        if self.error: raise RuntimeError('bridge startup failed') from self.error
        return self
    def close(self):
        self.stop.set(); self.thread.join(timeout=3)
