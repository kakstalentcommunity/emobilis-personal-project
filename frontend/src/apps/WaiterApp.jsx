import React,{useCallback,useState} from 'react';
import {api} from '../api/client.js';
import {EmptyState,ErrorMessage,Skeleton,StatusBadge} from '../components/States.jsx';
import {usePolling} from '../hooks/usePolling.js';
import {useStaffAlert} from '../hooks/useStaffAlert.js';
import {SoundControl} from '../components/SoundControl.jsx';
import {OrderClock} from '../components/OrderClock.jsx';

function TableCard({table,refresh}){
  const [method,setMethod]=useState('cash');
  async function move(id,status){await api(`/api/orders/${id}/status/`,{method:'POST',body:JSON.stringify({status})});refresh();}
  async function close(){await api(`/api/sessions/${table.session_id}/close/`,{method:'POST',body:JSON.stringify({method})});refresh();}
  return <article className="table-card"><div className="row-between"><h2>{table.label||`Table ${table.number}`}</h2><StatusBadge status={table.session_status}/></div><p>Total: <strong>KSh {table.total}</strong></p>
    {table.orders.map(order=><div key={order.id} className="order-card"><div className="row-between"><h3>Order #{order.id}</h3><span><StatusBadge status={order.status}/> <OrderClock createdAt={order.created_at}/></span></div><ul>{order.items.map((item,i)=><li key={i}>{item.quantity} × {item.name}</li>)}</ul>
      {order.status==='received'&&<button className="button" onClick={()=>move(order.id,'preparing')}>Send to kitchen</button>}
      {order.status==='preparing'&&<button className="button" onClick={()=>move(order.id,'ready')}>Ready for pickup</button>}
      {order.status==='ready'&&<button className="button" onClick={()=>move(order.id,'served')}>Mark served</button>}
    </div>)}
    {table.session_status!=='closed'&&<><label>Payment method <select value={method} onChange={e=>setMethod(e.target.value)}><option value="cash">Cash</option><option value="mpesa">M-Pesa confirmed</option></select></label><button className="button" onClick={close}>Close bill</button></>}
  </article>;
}

export default function WaiterApp(){
  const load=useCallback(()=>api('/api/waiter/tables/'),[]);
  const {data,error,loading,refresh}=usePolling(load,4000,{tables:[]});
  const alertEvents=(data?.tables||[]).flatMap(table=>(table.orders||[]).filter(order=>['received','ready'].includes(order.status)).map(order=>`order-${order.id}-${order.status}`));
  const alert=useStaffAlert(alertEvents,!loading&&!error,'waiter');
  return <main className="board-wrap"><p className="eyebrow">SERVICE</p><div className="staff-board-heading"><div><h1>Tables &amp; bills</h1><p>Update stages after coordinating with the kitchen; mark a dish served when it reaches the guest.</p></div><SoundControl {...alert} kind="waiter"/></div>{error&&<ErrorMessage message={error} retry={refresh}/>}<div className="table-grid">{loading?<Skeleton count={4}/>:data?.tables?.map(table=><TableCard key={table.id} table={table} refresh={refresh}/>)}{!loading&&!data?.tables?.length&&<EmptyState>No tables need service.</EmptyState>}</div></main>;
}
