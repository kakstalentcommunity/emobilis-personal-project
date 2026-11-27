import React,{useCallback,useState} from 'react';
import {api} from '../api/client.js';
import {EmptyState,ErrorMessage,Skeleton} from '../components/States.jsx';
import {usePolling} from '../hooks/usePolling.js';

function BarChart({rows}){
  const max=Math.max(1,...rows.map(row=>Number(row.revenue||row.minutes||row.units||0)));
  return <div className="chart-scroll"><div className="chart">{rows.map((row,index)=>{const value=Number(row.revenue||row.minutes||row.units||0);return <div key={index} className="bar" title={`${row.day||row.name}: ${value}`} style={{height:`${Math.max(4,value/max*100)}%`}}/>})}{!rows.length&&<EmptyState>No data yet.</EmptyState>}</div></div>;
}

export default function DashboardApp(){
  const [days,setDays]=useState(30);
  const [reportPeriod,setReportPeriod]=useState('daily');
  const [report,setReport]=useState(null);
  const [reportError,setReportError]=useState('');
  const [reportLoading,setReportLoading]=useState(false);
  const load=useCallback(async()=>{
    const suffix=`?days=${days}`;
    const [overview,sales,top,matrix,heat,prep,insights]=await Promise.all(['overview','sales-by-day','top-items','menu-matrix','heatmap','prep-times','insights'].map(name=>api(`/api/owner/analytics/${name}/${suffix}`)));
    return {overview,sales:sales.results,top:top.results,matrix:matrix.results,heat:heat.results,prep:prep.results,insights:insights.results};
  },[days]);
  const {data,error,loading,refresh}=usePolling(load,30000,null);
  const loadReport=useCallback(async()=>{
    setReportLoading(true);setReportError('');
    try{setReport(await api(`/api/owner/analytics/report/?period=${reportPeriod}`));}
    catch(e){setReportError(e.message);}
    finally{setReportLoading(false);}
  },[reportPeriod]);
  React.useEffect(()=>{loadReport();},[loadReport]);
  const cards=[['Revenue',`KSh ${data?.overview.revenue.toLocaleString()}`],['Orders',data?.overview.orders],['Average order',`KSh ${data?.overview.average_order_value.toFixed(0)}`],['Revenue per guest',`KSh ${data?.overview.revenue_per_guest.toFixed(0)}`],['Prep time',`${data?.overview.average_prep_minutes.toFixed(0)} min`]];
  return <main className="dashboard-wrap"><p className="eyebrow">OWNER</p><div className="row-between"><h1>Restaurant pulse</h1><label>Analytics range <select value={days} onChange={e=>setDays(Number(e.target.value))}><option value="7">Last 7 days</option><option value="30">Last 30 days</option><option value="60">Last 60 days</option></select></label></div>
    <section className="section-gap report-panel"><div className="row-between report-heading"><div><p className="eyebrow">SALES REPORT</p><h2>Choose a report period</h2></div><div className="report-controls"><label>Report period<select value={reportPeriod} onChange={e=>setReportPeriod(e.target.value)}><option value="daily">Today</option><option value="weekly">This week</option><option value="monthly">This month</option></select></label><a className="button" href={`/owner/reports/download/?period=${reportPeriod}`}>Download CSV</a></div></div>
      {reportError&&<ErrorMessage message={reportError} retry={loadReport}/>}{reportLoading&&!report?<Skeleton/>:report&&<><p className="report-date-range">{report.start} – {report.end}</p><div className="kpi-grid report-kpis"><article className="kpi"><span>Revenue</span><strong>KSh {report.revenue.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</strong></article><article className="kpi"><span>Orders</span><strong>{report.orders}</strong></article><article className="kpi"><span>Average order value</span><strong>KSh {report.average_order_value.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})}</strong></article></div><h3>Sales by day</h3>{report.daily.some(row=>row.revenue>0)?<BarChart rows={report.daily}/>:<EmptyState>No paid sales for this period.</EmptyState>}<h3>Items sold</h3>{report.items.length?<div className="table-scroll"><table className="menu-table"><thead><tr><th>Dish</th><th>Units</th><th>Revenue</th></tr></thead><tbody>{report.items.map(item=><tr key={item.menu_item__name}><td>{item.menu_item__name}</td><td>{item.units}</td><td>KSh {Number(item.revenue).toFixed(2)}</td></tr>)}</tbody></table></div>:<EmptyState>No items sold for this period.</EmptyState>}</>}</section>
    {error&&<ErrorMessage message={error} retry={refresh}/>}<section className="section-gap">{loading&&!data?<Skeleton count={4}/>:<div className="kpi-grid">{cards.map(([label,value])=><article className="kpi" key={label}><span>{label}</span><strong>{value}</strong>{data&&<small>{data.overview.changes[label==='Revenue'?'revenue':label==='Orders'?'orders':label==='Average order'?'average_order_value':label==='Revenue per guest'?'revenue_per_guest':'average_prep_minutes'].toFixed(1)}% vs prior period</small>}</article>)}</div>}</section>
    <section className="section-gap"><h2>Sales by day</h2>{data?<BarChart rows={data.sales}/>:<Skeleton/>}</section>
    <section className="section-gap"><h2>Top items</h2>{data?.top.length?<ol className="top-list">{data.top.slice(0,8).map(item=><li key={item.menu_item__id}>{item.menu_item__name} · {item.units} sold · KSh {item.revenue}</li>)}</ol>:<EmptyState>No sales recorded for this period.</EmptyState>}</section>
    <section className="section-gap"><h2>Menu matrix</h2><div className="matrix-grid">{['star','puzzle','plowhorse','dog'].map(name=><div key={name}><strong>{name}</strong><p>{data?.matrix.filter(item=>item.quadrant===name).map(item=>item.name).join(', ')||'No items'}</p></div>)}</div></section>
    <section className="section-gap"><h2>Prep time</h2>{data?<BarChart rows={data.prep}/>:<Skeleton/>}</section>
    <section className="section-gap"><h2>Service rhythm</h2><div className="heat-grid">{Array.from({length:84},(_,i)=>{const weekday=Math.floor(i/12)+1,hour=i%12+8,cell=data?.heat.find(item=>item.weekday===weekday&&item.hour===hour);return <div key={i} className="heat-cell" title={`Day ${weekday}, ${hour}:00 · ${cell?.count||0} orders`} style={{background:cell?.count?'#000':'#fff',opacity:cell?.count?Math.min(1,.2+cell.count/10):1}}/>})}</div></section>
    <section className="section-gap"><h2>Insights</h2><div className="insight-list">{data?.insights.map((item,i)=><article className="insight" key={i}><strong>{item.title}</strong><p>{item.detail}</p></article>)}</div></section>
  </main>;
}
