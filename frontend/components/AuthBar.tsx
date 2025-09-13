'use client'; import {supabase} from '../lib/supabase'; import {useEffect,useState} from 'react';
export default function AuthBar(){ const [u,setU]=useState<any>(null); const [email,setEmail]=useState('');
 useEffect(()=>{ const {data:{subscription}}=supabase.auth.onAuthStateChange((_e,s)=>{setU(s?.user??null); const t=s?.access_token; if(t) localStorage.setItem('sb-access-token',t); else localStorage.removeItem('sb-access-token');}); supabase.auth.getSession().then(({data})=>{setU(data.session?.user??null); const t=data.session?.access_token; if(t) localStorage.setItem('sb-access-token',t);}); return ()=>subscription.unsubscribe();},[]);
 if(!u){ return (<div style={{display:'flex',gap:8}}><input placeholder='email' value={email} onChange={e=>setEmail(e.target.value)} /><button onClick={async()=>{await supabase.auth.signInWithOtp({email, options:{ emailRedirectTo: window.location.origin }}); alert('Magic link sent');}}>Sign in</button></div>)}
 return (<div style={{display:'flex',gap:8,alignItems:'center'}}><span>{u.email}</span><button onClick={()=>supabase.auth.signOut()}>Sign out</button></div>);
}
