import functools
import time
from datetime import datetime

def log_action(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        vreme = datetime.now().strftime("%H:%M:%S")
        print(f"\n[LOG] {vreme} - POZIV: {func.__name__}")
        start = time.time()
        result = func(*args, **kwargs)
        print(f"[LOG] {vreme} - ZAVRŠIO: {func.__name__} ({time.time()-start:.2f}s)")
        print(f"[LOG] REZULTAT: {result[:50] if result else result}")
        return result
    return wrapper