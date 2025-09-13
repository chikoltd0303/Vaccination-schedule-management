'use client'; import {useEffect,useState} from 'react'; import {api} from '../lib/api'; import {useT} from '../components/I18nProvider';
type H={id:string;name:string;category:string;birthdate?:string|null}; type V={code:string;label_en:string;label_ja:string}; type R={id:string;horse_id:string;vaccine_code:string;manufacturer?:string|null;lot_no?:string|null;latest_date:string;next_date:string};
export default function Page(){ const t=useT(); const [hs,setHs]=useState<H[]>([]); const [vs,setVs]=useState<V[]>([]); const [rs,setRs]=useState<R[]>([]);
 const [h,setH]=useState({name:'',category:'racehorse',birthdate:''}); const [rec,setRec]=useState({horse_id:'',vaccine_code:'influenza',manufacturer:'',lot_no:'',latest_date:''}); const [pv,setPv]=useState<any>({});
 async function refresh(){ const [a,b,c]=await Promise.all([api('/horses'),api('/vaccines/types'),api('/records')]); setHs(a); setVs(b); setRs(c); } useEffect(()=>{refresh();},[]);
 return (<main><h1>{t('title')}</h1>
 <section style={{border:'1px solid #ddd',padding:16,borderRadius:8,marginBottom:16}}><h2>{t('add_horse')}</h2>
 <div style={{display:'grid',gridTemplateColumns:'1fr 1fr 1fr 120px',gap:8}}><input placeholder={t('name')} value={h.name} onChange={e=>setH({...h,name:e.target.value})}/>
 <select value={h.category} onChange={e=>setH({...h,category:e.target.value})}>{['broodmare','racehorse','two_year_old','yearling','foal'].map(k=>(<option key={k} value={k}>{t(k)}</option>))}</select>
 <input type="date" value={h.birthdate} onChange={e=>setH({...h,birthdate:e.target.value})}/>
 <button onClick={async()=>{await api('/horses',{method:'POST',body:JSON.stringify(h)}); setH({name:'',category:'racehorse',birthdate:''}); refresh();}}>{t('create')}</button></div></section>
 <section style={{border:'1px solid #ddd',padding:16,borderRadius:8,marginBottom:16}}><h2>{t('add_record')}</h2>
 <div style={{display:'grid',gridTemplateColumns:'1fr 1fr 1fr 1fr 1fr 120px',gap:8}}>
 <select value={rec.horse_id} onChange={e=>setRec({...rec,horse_id:e.target.value})}><option value="">-- horse --</option>{hs.map(x=>(<option key={x.id} value={x.id}>{x.name}</option>))}</select>
 <select value={rec.vaccine_code} onChange={e=>setRec({...rec,vaccine_code:e.target.value})}>{vs.map(v=>(<option key={v.code} value={v.code}>{v.label_ja}</option>))}</select>
 <input placeholder={t('manufacturer')} value={rec.manufacturer} onChange={e=>setRec({...rec,manufacturer:e.target.value})}/>
 <input placeholder={t('lot_no')} value={rec.lot_no} onChange={e=>setRec({...rec,lot_no:e.target.value})}/>
 <input type="date" value={rec.latest_date} onChange={e=>setRec({...rec,latest_date:e.target.value})}/>
 <button onClick={async()=>{ if(!rec.horse_id||!rec.latest_date) return alert('required'); const p=await api('/records',{method:'POST',body:JSON.stringify(rec)}); setRec({...rec,manufacturer:'',lot_no:'',latest_date:''}); setPv(p); refresh(); }}>保存</button>
 </div></section>
 <section style={{border:'1px solid #ddd',padding:16,borderRadius:8}}><h2>{t('records')}</h2>
 <table width="100%" style={{borderCollapse:'collapse'}}><thead><tr><th>{t('name')}</th><th>{t('vaccine_type')}</th><th>{t('manufacturer')}</th><th>{t('lot_no')}</th><th>{t('latest_date')}</th><th>{t('next_date')}</th></tr></thead>
 <tbody>{rs.map(r=>{ const hh=hs.find(x=>x.id===r.horse_id); const vv=vs.find(x=>x.code===r.vaccine_code); return (<tr key={r.id}><td>{hh?.name}</td><td>{vv?.label_ja}</td><td>{r.manufacturer}</td><td>{r.lot_no}</td><td>{r.latest_date}</td><td>{r.next_date}</td></tr>)})}</tbody></table></section>
 </main>); }
