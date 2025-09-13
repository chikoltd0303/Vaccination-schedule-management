'use client'; import React,{createContext,useContext,useMemo} from 'react'; import en from '../locales/en.json'; import ja from '../locales/ja.json';
const dicts:any={en,ja}; const C=createContext({t:(k:string)=>k}); export default function I18nProvider({children}:{children:React.ReactNode}){
 const loc = typeof window==='undefined' ? 'ja' : (navigator.language.startsWith('ja')?'ja':'en'); const d=dicts[loc] || dicts.ja; const v=useMemo(()=>({t:(k:string)=>d[k]??k}),[d]);
 return <C.Provider value={v}>{children}</C.Provider>;} export const useT=()=>useContext(C).t;
