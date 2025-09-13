export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:8001';
export function authHeaders(){ const t = typeof window!=='undefined'?localStorage.getItem('sb-access-token'):null; return t?{Authorization:`Bearer ${t}`}:{}};
export async function api(path:string, init?:RequestInit){ const r=await fetch(`${API_BASE}${path}`,{headers:{'Content-Type':'application/json',...authHeaders()},...init}); if(!r.ok){throw new Error(await r.text())}; return r.json(); }
