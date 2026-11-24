import { useEffect, useState } from 'react'
import { Lock, LoaderCircle, Sparkles } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import ResumePreview from '../components/resumes/ResumePreview'
import { billingApi } from '../api/billing'
export const premiumTemplates = ['executive','technical','academic','creative','modern-serif','midnight','editorial','signature']
export const templates = [
{id:'classic',premium:false},{id:'modern-blue',premium:false},{id:'minimalist',premium:false},{id:'compact',premium:false},
{id:'executive',premium:true},{id:'technical',premium:true},{id:'academic',premium:true},{id:'creative',premium:true},
{id:'modern-serif',premium:true},{id:'midnight',premium:true},{id:'editorial',premium:true},{id:'signature',premium:true},
]
const sampleResume={resume_title:'Mebrie Awoke',full_name:'Mebrie Awoke',professional_title:'Software Developer',email:'mebrie@example.com',phone:'+251 900 000 000',location:'Addis Ababa, Ethiopia',links:[{label:'LinkedIn',url:'linkedin.com/in/mebrie'}],professional_summary:'Software developer focused on building reliable digital products and thoughtful user experiences.',experience_entries:[{employer:'Technology Company',role:'Software Developer',start_date:'2023',end_date:'Present',description:'Designed and delivered web applications, APIs, and user-focused software solutions.'}],education_entries:[{institution:'University',degree:'BSc, Information Systems',start_date:'2021',end_date:'2025',description:''}],skills_list:['Python','React','Django','API design'],projects:[{name:'Digital Platform',description:'Built a scalable platform for digital services.'}],certifications:['Machine Learning with Python'],languages:['English']}
export default function Templates(){
 const [premium,setPremium]=useState(false),[loading,setLoading]=useState(true),navigate=useNavigate()
 useEffect(()=>{let active=true;billingApi.getSubscription().then(data=>{if(active)setPremium(Boolean(data.premium_active))}).catch(()=>{}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[])
 function choose(item){if(item.premium&&!premium){navigate('/billing');return}navigate(`/resumes/new?template=${item.id}`)}
 return <main className="templates-page templates-gallery"><div className="templates-heading"><span className="eyebrow">RESUME DESIGN LIBRARY</span><h1>Choose a template</h1></div>
 <div className="template-grid template-grid-clean">{templates.map(item=>{const locked=item.premium&&!premium;return <button type="button" key={item.id} className={`template-card template-card-visual ${locked?'template-card-locked':''}`} onClick={()=>choose(item)} aria-label={locked?'Premium template. Upgrade to use.':'Choose resume design'}><div className="template-card-preview"><ResumePreview resume={sampleResume} template={item.id} compact/></div>{locked&&<span className="template-lock"><Lock size={13}/> PREMIUM</span>}</button>})}</div>
 {loading&&<div className="template-loading"><LoaderCircle className="spin" size={16}/> Checking your plan…</div>}
 {!premium&&<div className="template-premium-note"><Sparkles size={16}/><span>Unlock 8 additional professional designs with Premium.</span></div>}</main>
}
