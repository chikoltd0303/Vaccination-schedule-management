
import httpx, time, jwt, os
from fastapi import Header, HTTPException
_cached = None; _at = 0
async def _jwks():
    global _cached, _at
    if not _cached or time.time()-_at>3600:
        async with httpx.AsyncClient() as c:
            r = await c.get(os.getenv('SUPABASE_JWKS_URL'))
            r.raise_for_status(); _cached = r.json(); _at=time.time()
    return _cached

async def require_user(authorization: str | None = Header(None)) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "missing token")
    token = authorization.split(" ",1)[1]
    keys = await _jwks()
    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    key = None
    for k in keys["keys"]:
        if k["kid"]==kid:
            key = jwt.algorithms.RSAAlgorithm.from_jwk(k); break
    if not key: raise HTTPException(401,"key not found")
    aud = os.getenv("SUPABASE_JWT_AUDIENCE","authenticated")
    payload = jwt.decode(token, key=key, algorithms=[header["alg"]], audience=aud)
    sub = payload.get("sub")
    if not sub: raise HTTPException(401,"no sub")
    return sub
