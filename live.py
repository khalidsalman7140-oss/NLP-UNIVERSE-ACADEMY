"""Single-worker event notification and authenticated arena presence."""
import asyncio
from threading import Lock
lock=Lock(); rooms={}
def notify(code):
    with lock:
        for loop,event,_ in tuple(rooms.get(code,{}).values()):
            try: loop.call_soon_threadsafe(event.set)
            except RuntimeError: pass

def online(code):
    with lock: return {name for _,_,name in rooms.get(code,{}).values()}

async def stream(ws,code,name,authorize):
    from starlette.websockets import WebSocketDisconnect
    from starlette.concurrency import run_in_threadpool
    event=asyncio.Event(); loop=asyncio.get_running_loop(); key=object()
    with lock:
        members=rooms.setdefault(code,{})
        if len(members)>=145: members=None
        else: members[key]=(loop,event,name)
    if members is None: return await ws.close(1013)
    async def send():
        while True:
            event.clear()
            if not await run_in_threadpool(authorize):
                await ws.close(1008);return
            await ws.send_json({'type':'arena-update'})
            try: await asyncio.wait_for(event.wait(),timeout=20)
            except TimeoutError: pass
    async def receive():
        while True:
            if (await ws.receive())['type']=='websocket.disconnect':return
    tasks=[]
    try:
        await ws.accept();notify(code);tasks=[asyncio.create_task(send()),asyncio.create_task(receive())]; await asyncio.wait(tasks,return_when=asyncio.FIRST_COMPLETED)
    except (WebSocketDisconnect,RuntimeError):pass
    finally:
        for t in tasks:t.cancel()
        if tasks: await asyncio.gather(*tasks,return_exceptions=True)
        with lock:
            rooms.get(code,{}).pop(key,None)
            if not rooms.get(code): rooms.pop(code,None)
        notify(code)
