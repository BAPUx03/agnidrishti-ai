import {useEffect,useState}
 from 'react'
import {CircleMarker,MapContainer,TileLayer} from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import {Activity,AlertTriangle,BarChart3,Bell,BrainCircuit,ChevronRight,CloudRain,Command,Database,Flame,Fullscreen,Layers,MapPin,Menu,MessageSquare,Navigation,RefreshCw,Search,Send,Settings,ShieldCheck,SlidersHorizontal,Sun,Thermometer,Wind,X,Zap}
 from 'lucide-react'
import {Line,LineChart,ResponsiveContainer,Tooltip,XAxis,YAxis,CartesianGrid}
 from 'recharts'
import './styles.css'
type Region={name:string;state:string;risk:number;level:string;temp:string;humidity:string;wind:string;rain:string;driver:string;x:number;y:number;trend:string}
type LiveEvent={event_id:string;centroid_latitude:number;centroid_longitude:number;risk_score?:number;risk_priority?:string;state?:string;latest_classification?:string;confidence?:number;last_seen?:string;max_frp?:number}

const regions:Region[]=[{name:'Balaghat',state:'Madhya Pradesh',risk:91,level:'CRITICAL',temp:'39.8°C',humidity:'16%',wind:'31 km/h',rain:'0 mm',driver:'Low humidity + strong winds',x:54,y:49,trend:'+8%'}
,{name:'Seoni',state:'Madhya Pradesh',risk:87,level:'VERY HIGH',temp:'38.6°C',humidity:'18%',wind:'28 km/h',rain:'0 mm',driver:'Prolonged dry conditions',x:51,y:53,trend:'+6%'}
,{name:'Mandla',state:'Madhya Pradesh',risk:82,level:'VERY HIGH',temp:'37.9°C',humidity:'21%',wind:'25 km/h',rain:'0 mm',driver:'Elevated temperature',x:57,y:54,trend:'+4%'}
,{name:'Gadchiroli',state:'Maharashtra',risk:76,level:'HIGH',temp:'36.8°C',humidity:'25%',wind:'22 km/h',rain:'1 mm',driver:'Dry forest fuel',x:55,y:62,trend:'+2%'}
,{name:'Simdega',state:'Jharkhand',risk:64,level:'HIGH',temp:'35.2°C',humidity:'31%',wind:'18 km/h',rain:'0 mm',driver:'Rainfall deficit',x:65,y:52,trend:'+1%'}
]
const nav:any[]=[['overview',Command,'Overview'],['monitoring',Activity,'Live Monitoring'],['map',MapPin,'India Fire Map'],['risk',AlertTriangle,'Risk Intelligence'],['weather',CloudRain,'Weather Intelligence'],['alerts',Bell,'Active Alerts'],['analytics',BarChart3,'Historical Analytics'],['projection',Navigation,'Risk Projection'],['response',ShieldCheck,'Emergency Response'],['sources',Database,'Data Sources'],['status',Activity,'System Status'],['settings',Settings,'Settings']]
const chart=[['00:00',54,28],['04:00',58,27],['08:00',66,24],['12:00',78,20],['16:00',84,18],['Now',91,16]].map(([time,risk,humidity])=>({time,risk,humidity}
))
const sev=(s:string)=>s.toLowerCase().replace(' ','-');const Badge=({children}
:{children:string}
)=><span className={'badge '+sev(children)}
><i/>{children}
</span>;
function Panel({title,sub,children,cls='',action}
:{title?:string;sub?:string;children:any;cls?:string;action?:any}
){return <section className={'panel '+cls}
>{title&&<div className="panel-head"><div><h2>{title}
</h2>{sub&&<p>{sub}
</p>}
</div>{action}
</div>}
{children}
</section>}

function Header({title,copy,actions}
:{title:string;copy:string;actions?:any}
){return <div className="page-header"><div><div className="eyebrow">COMMAND CENTRE <span>DEMO INTELLIGENCE</span></div><h1>{title}
</h1><p>{copy}
</p></div>{actions&&<div className="header-actions">{actions}
</div>}
</div>}

function Map({region,setRegion,large=false}
:{region:Region;setRegion:(r:Region)=>void;large?:boolean}
){const [layers,setLayers]=useState(false);return <Panel title="Live Wildfire Risk Map" sub="Regional fire-risk and environmental intelligence across India" cls={'map-card '+(large?'large-map':'')}
 action={<Badge>MONITORING</Badge>}
><div className="map-stage"><div className="grid"/><div className="india"><svg viewBox="0 0 260 320"><path d="M111 15L147 29l8 24 26 11-8 24 21 23-10 25 14 22-13 23 9 21-16 25-12 44-18 35-14-17-8-40-21-18-8-27-19-20 5-25-21-22 11-18-12-25 17-17-6-26 24-6z"/><path d="M72 94l55 15 54-45M73 119l111 17M83 159l102 22M105 231l73-4M127 109l-1 140"/></svg></div>{regions.map(r=><button className={'hotspot '+sev(r.level)+(r.name===region.name?' selected':'')}
 style={{left:r.x+'%',top:r.y+'%'}
}
 onClick={()=>setRegion(r)}
 key={r.name}
><i/><b>{r.name}
</b></button>)}
<div className="map-controls"><button>+</button><button>−</button><button onClick={()=>setLayers(!layers)}
><Layers size={15}
/></button><button><Fullscreen size={15}
/></button></div>{layers&&<div className="layers"><b>MAP LAYERS</b>{['Fire Risk','Fire Hotspots','Temperature','Humidity','Wind','Rainfall','Administrative Boundaries'].map((x,i)=><label key={x}
><input type="checkbox" defaultChecked={i<2}
/>{x}
</label>)}
</div>}
<div className="legend"><b>FIRE RISK</b>{['LOW','MODERATE','HIGH','VERY HIGH','CRITICAL'].map(x=><span className={sev(x)}
 key={x}
><i/>{x}
</span>)}
</div><div className="map-popup"><small>SELECTED REGION</small><h3>{region.name}
</h3><p>{region.state}
</p><strong>{region.risk}
 <Badge>{region.level}
</Badge></strong><div><span><Thermometer/> {region.temp}
</span><span><CloudRain/> {region.humidity}
</span><span><Wind/> {region.wind}
</span></div><button className="text">View analysis <ChevronRight size={13}
/></button></div></div></Panel>}

function RiskMeter({r}
:{r:Region}
){return <Panel title="Current Fire Risk" sub="Composite environmental risk score" cls="risk-meter"><div className="meter-content"><div className="meter" style={{'--score':r.risk} as any}><div><b>{r.risk}
</b><small>/100</small><Badge>{r.level}
</Badge></div></div><div className="factors">{[['Temperature',27],['Low humidity',22],['Wind activity',18],['Rain deficit',11],['Hotspot signal',6]].map(([x,n])=><div key={String(x)}
><span>{x}
</span><b>+{n}
</b><i><em style={{width:Number(n)*3+'%'}
}
/></i></div>)}
</div></div></Panel>}

function Weather({r}
:{r:Region}
){return <Panel title="Weather Intelligence" sub={'Environmental conditions · '+r.name}
 cls="weather"><div>{[['Temperature',r.temp,Thermometer,'+2.4°C'],['Humidity',r.humidity,CloudRain,'−8%'],['Wind speed',r.wind,Wind,'NE'],['Rainfall',r.rain,CloudRain,'Last 24h']].map(([n,v,I,d]:any)=><article key={n}
><I/><span>{n}
</span><b>{v}
</b><small>{d}
</small></article>)}
</div></Panel>}

function Chart(){return <Panel title="Environmental Conditions" sub="Risk increased sharply as humidity declined" cls="chart-panel" action={<div className="tabs"><b>24H</b><span>3D</span><span>7D</span></div>}
><div className="chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={chart}
><CartesianGrid stroke="#244050" vertical={false}
/><XAxis dataKey="time"/><YAxis width={25}
/><Tooltip contentStyle={{background:'#102330',border:'1px solid #294657',borderRadius:8}
}
/><Line type="monotone" dataKey="risk" stroke="#ff6b35" strokeWidth={2.5}
 dot={false}
/><Line type="monotone" dataKey="humidity" stroke="#38bdf8" strokeWidth={2}
 dot={false}
/></LineChart></ResponsiveContainer></div><div className="chart-key"><span><i/> Fire risk</span><span><i/> Humidity</span><small>Frontend demonstration data</small></div></Panel>}

function Regions({r,setRegion}
:{r:Region;setRegion:(x:Region)=>void}
){return <Panel title="Top Risk Regions" sub="Prioritised by current risk score" cls="regions">{regions.slice(0,4).map((x,i)=><button className={r.name===x.name?'selected':''}
 onClick={()=>setRegion(x)}
 key={x.name}
><strong>0{i+1}
</strong><span><b>{x.name}
</b><small>{x.state}
</small></span><em>{x.trend}
</em><div><b>{x.risk}
</b><Badge>{x.level}
</Badge></div></button>)}
</Panel>}

function Alerts(){return <Panel title="Active Alerts" sub="Attention required across monitored regions" cls="alerts">{regions.slice(0,3).map((x,i)=><article className={sev(x.level)}
 key={x.name}
><AlertTriangle/><div><Badge>{x.level}
</Badge><h3>{i?'Elevated wildfire conditions':'Extreme fire risk'}
</h3><p>{x.name}
, {x.state}
 · {x.risk}
/100</p><small>Extreme heat · Low humidity · Strong wind</small></div></article>)}
</Panel>}

function Insights(){let d=[['RAPID RISK INCREASE','Risk increased 23% over the last 6 hours.',Zap],['CRITICAL DRYNESS','Relative humidity has dropped below 20%.',CloudRain],['STRONG WIND ACTIVITY','Wind gusts exceed 35 km/h.',Wind],['NO RECENT RAINFALL','Dry conditions continue across the region.',Sun]];return <Panel title="Agni Insights" sub="Automated environmental interpretation" cls="insights">{d.map(([a,b,I]:any)=><article key={a}
><I/><div><b>{a}
</b><p>{b}
</p><small>Updated 2 min ago</small></div></article>)}
</Panel>}

function Stat({a,b,c,I}
:{a:string;b:string;c:string;I:any}
){return <article className="stat"><I/><small>{a}
</small><b>{b}
</b><span>{c}
</span></article>}

function Table(){const [q,setQ]=useState('');return <Panel title="Monitoring Table" sub="Frontend demonstration dataset" cls="table-panel" action={<div className="search"><Search size={14}
/><input value={q}
 onChange={e=>setQ(e.target.value)}
 placeholder="Search region"/><SlidersHorizontal size={14}
/></div>}
><div className="table-wrap"><table><thead><tr>{['Region','Temperature','Humidity','Wind','Rain','Risk','Status','Last updated'].map(x=><th key={x}
>{x}
</th>)}
</tr></thead><tbody>{regions.filter(x=>(x.name+x.state).toLowerCase().includes(q.toLowerCase())).map(x=><tr key={x.name}
><td><b>{x.name}
</b><small>{x.state}
</small></td><td>{x.temp}
</td><td>{x.humidity}
</td><td>{x.wind}
</td><td>{x.rain}
</td><td><b>{x.risk}
</b></td><td><Badge>{x.level}
</Badge></td><td>2 min ago</td></tr>)}
</tbody></table></div></Panel>}

function Overview({r,setRegion}
:{r:Region;setRegion:(x:Region)=>void}
){return <><Header title="Wildfire Intelligence Overview" copy="Monitor wildfire risk, environmental conditions and critical regions across India." actions={<><button className="secondary"><RefreshCw size={14}
/> Refresh data</button><button className="primary"><Fullscreen size={14}
/> Command centre</button></>}
/><div className="stats">{[['Active alerts','12','3 critical',Bell],['High risk regions','08','Across 5 states',MapPin],['Critical zones','03','Requires attention',AlertTriangle],['Average fire risk','68','↑ 8% from yesterday',Flame],['Regions monitored','36','India coverage',Activity],['System health','99.8%','● Operational',ShieldCheck]].map(([a,b,c,I]:any)=><Stat a={a}
 b={b}
 c={c}
 I={I}
 key={a}
/>)}
</div><div className="main-grid"><Map region={r}
 setRegion={setRegion}
/><Regions r={r}
 setRegion={setRegion}
/></div><div className="three-grid"><RiskMeter r={r}
/><Weather r={r}
/><Panel title="Why is risk high?" sub="Primary environmental explanation" cls="why"><b>{r.risk}
<small> VERY HIGH RISK</small></b><p>High temperature, low humidity and strong wind are creating favourable conditions for rapid wildfire spread.</p><div><small>PRIMARY DRIVER</small><strong>{r.driver}
</strong></div></Panel></div><div className="bottom-grid"><Chart/><Alerts/><Insights/></div></>}

function Chat({r,open,setOpen}
:{r:Region;open:boolean;setOpen:(x:boolean)=>void}
){const [sent,setSent]=useState(false);const [v,setV]=useState('');const [question,setQuestion]=useState('');const [answer,setAnswer]=useState('');const [thinking,setThinking]=useState(false);let send=async()=>{if(!v.trim()||thinking)return;const asked=v.trim();setQuestion(asked);setSent(true);setV('');setThinking(true);setAnswer('');try{const response=await fetch((import.meta.env.VITE_API_BASE_URL||'http://localhost:8000')+'/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:[{role:'user',content:asked}]})});const data=await response.json();if(!response.ok)throw Error(data.detail||'AI service unavailable');setAnswer(data.answer)}catch{setAnswer('The AI service is currently unavailable. This response has not been generated from verified evidence.')}finally{setThinking(false)}
}
;return <>{<button className="ai-button" onClick={()=>setOpen(true)}
><BrainCircuit/><span><b>AGNI AI</b><small>Ask the analyst</small></span></button>}
{open&&<><div className="shade" onClick={()=>setOpen(false)}
/><aside className="chat-drawer"><header><div><BrainCircuit/><span><b>AGNI AI</b><small>Wildfire Intelligence Assistant</small></span></div><button onClick={()=>setOpen(false)}
><X/></button></header><div className="context">ANALYSING · <b>{r.name}
, {r.state}
</b><Badge>READY</Badge></div><main><article className="ai-msg"><small>AGNI AI</small><p>I’m ready to interpret wildfire intelligence for <b>{r.name}
</b>.</p></article>{sent&&<><article className="user-msg">{question}</article><article className="ai-msg response"><small>{thinking?'ANALYSING':'AI RESPONSE'}</small><h3>{r.level}
 <b>{r.risk}
<em>/100</em></b></h3><p>{thinking?'Generating a response from the configured AI service…':answer||'No AI response is available.'}</p><div><span>Temperature <b>{r.temp}
</b></span><span>Humidity <b>{r.humidity}
</b></span><span>Wind <b>{r.wind}
</b></span></div></article></>}
<small className="suggested">SUGGESTED QUESTIONS</small><div className="chips">{['Why is this region high risk?','Which areas need attention?','Analyse current weather.','Where could fire spread?'].map(x=><button onClick={()=>{setV(x)}}
 key={x}
>{x}
</button>)}
</div></main><footer><input value={v}
 onChange={e=>setV(e.target.value)}
 onKeyDown={e=>e.key==='Enter'&&send()}
 placeholder="Ask Agni AI about this region…"/><button onClick={send}
><Send size={16}
/></button><small>AI responses use the configured backend service.</small></footer></aside></>}
</>}

function LiveEventMap(){const [events,setEvents]=useState<LiveEvent[]>([]);const [selected,setSelected]=useState<LiveEvent|null>(null);const [loading,setLoading]=useState(true);const [error,setError]=useState('');const [attempt,setAttempt]=useState(0);useEffect(()=>{let active=true;setLoading(true);setError('');fetch((import.meta.env.VITE_API_BASE_URL||'http://localhost:8000')+'/api/events').then(async response=>{if(!response.ok)throw Error('Event service unavailable');return response.json()}).then((data:LiveEvent[])=>{if(active){setEvents(data);setSelected(data[0]||null)}}).catch(()=>{if(active)setError('Verified event data could not be loaded. Check the backend connection and try again.')}).finally(()=>{if(active)setLoading(false)});return()=>{active=false}},[attempt]);const color=(priority?:string)=>priority==='CRITICAL'?'#ef4444':priority==='HIGH'?'#f97316':priority==='MEDIUM'?'#eab308':'#22c55e';const status=error?'BACKEND UNAVAILABLE':loading?'CONNECTING':'BACKEND EVENT FEED';return <Panel title="Verified Fire Event Map" sub="Markers are plotted from the existing backend event feed; not demo locations." cls="live-event-map" action={<span className={'feed-status '+(error?'unavailable':'')}>{status}</span>}><div className="event-map-wrap"><MapContainer center={[22.7,79.2]} zoom={5} className="event-map"><TileLayer attribution="© OpenStreetMap contributors" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/>{events.map(event=><CircleMarker key={event.event_id} center={[event.centroid_latitude,event.centroid_longitude]} radius={event.risk_priority==='CRITICAL'?11:8} pathOptions={{color:color(event.risk_priority),fillColor:color(event.risk_priority),fillOpacity:.85,weight:2}} eventHandlers={{click:()=>setSelected(event)}}/>)}</MapContainer>{loading&&<div className="map-state">Loading verified events…</div>}{error&&<div className="map-state error-state"><span>{error}</span><button onClick={()=>setAttempt(value=>value+1)}>Retry connection</button></div>}<div className="event-legend"><b>VERIFIED EVENT RISK</b><span><i/> Critical</span><span><i/> High</span><span><i/> Medium</span></div>{selected&&<aside className="event-inspector"><small>VERIFIED EVENT</small><h3>{selected.event_id}</h3><p><MapPin size={12}/>{selected.state||'State unavailable'}</p><div><b>{selected.risk_score??'—'}</b><Badge>{selected.risk_priority||'UNASSESSED'}</Badge></div><dl><dt>Classification</dt><dd>{selected.latest_classification||'Pending review'}</dd><dt>Confidence</dt><dd>{selected.confidence??'—'}%</dd><dt>Maximum FRP</dt><dd>{selected.max_frp??'—'}</dd><dt>Last seen</dt><dd>{selected.last_seen?new Date(selected.last_seen).toLocaleString():'—'}</dd></dl></aside>}</div></Panel>}

function Generic({page,r,setRegion}
:{page:string;r:Region;setRegion:(x:Region)=>void}
){let titles:any={monitoring:['Live Monitoring','A regional watchlist for environmental conditions and fire-risk signals across India.'],map:['India Fire Map','A dedicated GIS intelligence workspace for risk layers and selected-region analysis.'],risk:['Risk Intelligence','National ranking of wildfire risk based on environmental conditions.'],weather:['Weather Intelligence','Scientific weather signals and their impact on wildfire risk.'],alerts:['Active Alerts','Prioritised wildfire intelligence requiring analyst attention.'],analytics:['Historical Analytics','Trend analysis across risk, weather and alert activity.'],projection:['Risk Projection','AI-assisted analytical estimates. Projection is not a guaranteed outcome.'],response:['Emergency Response','Response planning context for the current critical zone.'],sources:['Data Sources','Availability of integrated intelligence sources.'],status:['System Status','Service health and system activity.'],settings:['Settings','Configure command centre preferences.']}
[page];if(page==='map')return <><Header title={titles[0]}
 copy={titles[1]}
/><LiveEventMap/></>;return <><Header title={titles[0]}
 copy={titles[1]}
/><div className="generic"><Chart/><Regions r={r}
 setRegion={setRegion}
/><Weather r={r}
/><RiskMeter r={r}
/></div>{['monitoring','risk','alerts','analytics'].includes(page)&&<Table/>}
{page==='response'&&<div className="response"><Panel title="Selected Critical Zone" sub="Current coordination context"><div className="zone"><Badge>CRITICAL</Badge><h2>{r.name}
</h2><p>{r.state}
</p><b>{r.risk}
 <small>/100 risk score</small></b><span>Potential spread <strong>North-East → South-West</strong></span></div></Panel><Panel title="Recommended Actions" sub="Informational recommendations only"><div className="actions">{['Increase forest patrol','Deploy drone surveillance','Alert local authorities','Monitor nearby villages','Prepare response teams'].map((x,i)=><div key={x}
>0{i+1}
<b>{x}
</b><ChevronRight/></div>)}
</div></Panel></div>}
</>}

export default function App(){const [page,setPage]=useState('overview'),[r,setR]=useState(regions[0]),[mobile,setMobile]=useState(false),[chat,setChat]=useState(false);let current=nav.find(x=>x[0]===page)?.[2]||'Overview';return <div className="app"><aside className={mobile?'open':''}
><div className="brand"><Flame/><span><b>AGNI DRISHTI</b><small>Wildfire Intelligence</small></span></div><nav>{nav.map(([k,I,n]:any)=><button className={page===k?'active':''}
 onClick={()=>{setPage(k);setMobile(false)}
}
 key={k}
><I/><span>{n}
</span></button>)}
</nav><footer><span>●</span><b>Operational</b><small>v1.0</small></footer></aside>{mobile&&<div className="mobile-shade" onClick={()=>setMobile(false)}
/>}
<main className="app-main"><header className="topbar"><button className="mobile-menu" onClick={()=>setMobile(true)}
><Menu/></button><div className="crumb">Command Centre <ChevronRight/> <b>{current}
</b></div><div><label className="global-search"><Search/><input placeholder="Search location"/></label><button className="location"><MapPin/> {r.name}
</button><button className="notify"><Bell/></button><span className="monitoring">● MONITORING<small>Demo mode</small></span><b className="avatar">AD</b></div></header><div className="canvas">{page==='overview'?<Overview r={r}
 setRegion={setR}
/>:<Generic page={page}
 r={r}
 setRegion={setR}
/>}
</div></main><Chat r={r}
 open={chat}
 setOpen={setChat}
/></div>}
