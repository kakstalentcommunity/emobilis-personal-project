import React,{useCallback,useEffect,useMemo,useRef,useState} from 'react';
import {api} from '../api/client.js';
import {ErrorMessage} from '../components/States.jsx';

const queueKey=slug=>`tabletap:till-queue:${slug}`;
const catalogKey=slug=>`tabletap:till-catalog:${slug}`;
const paymentsKey=slug=>`tabletap:till-payments:${slug}`;
const newId=()=>globalThis.crypto?.randomUUID?.()||`${Date.now()}-${Math.random().toString(16).slice(2)}`;

export default function TillApp({config}){
  const slug=config.restaurant||'default';
  const [catalog,setCatalog]=useState(null);
  const [queue,setQueue]=useState(()=>{try{return JSON.parse(localStorage.getItem(queueKey(slug))||'[]')}catch{return []}});
  const [pendingPayments,setPendingPayments]=useState(()=>{try{return JSON.parse(localStorage.getItem(paymentsKey(slug))||'[]')}catch{return []}});
  const [cart,setCart]=useState({});
  const [mode,setMode]=useState('dine_in');
  const [tableId,setTableId]=useState('');
  const [method,setMethod]=useState('cash');
  const [phone,setPhone]=useState('');
  const [note,setNote]=useState('');
  const [category,setCategory]=useState('All');
  const [offline,setOffline]=useState(!navigator.onLine);
  const [busy,setBusy]=useState(false);
  const [notice,setNotice]=useState('');
  const [error,setError]=useState('');
  const [receipts,setReceipts]=useState([]);
  const [paymentPrompt,setPaymentPrompt]=useState(null);
  const syncLock=useRef(false);
  const categories=useMemo(()=>['All',...new Set((catalog?.menu||[]).map(item=>item.category))],[catalog]);
  const items=(catalog?.menu||[]).filter(item=>category==='All'||item.category===category);
  const cartItems=Object.entries(cart).filter(([,quantity])=>quantity>0).map(([id,quantity])=>({menu_item_id:Number(id),quantity}));
  const total=cartItems.reduce((sum,row)=>sum+Number(catalog?.menu.find(item=>item.id===row.menu_item_id)?.price||0)*row.quantity,0);

  const persistQueue=useCallback(next=>{setQueue(next);localStorage.setItem(queueKey(slug),JSON.stringify(next))},[slug]);
  const persistPayments=useCallback(next=>{setPendingPayments(next);localStorage.setItem(paymentsKey(slug),JSON.stringify(next))},[slug]);
  const rememberPending=useCallback(payment=>setPendingPayments(current=>{const next=[...current.filter(item=>item.session_id!==payment.session_id),payment];localStorage.setItem(paymentsKey(slug),JSON.stringify(next));return next}),[slug]);
  const loadCatalog=useCallback(async()=>{
    try{const data=await api('/api/staff/till/');setCatalog(data);localStorage.setItem(catalogKey(slug),JSON.stringify(data));setError('')}
    catch(problem){try{const cached=JSON.parse(localStorage.getItem(catalogKey(slug))||'null');if(cached)setCatalog(cached);else setError(problem.message)}catch{setError(problem.message)}}
  },[slug]);
  useEffect(()=>{try{const cached=JSON.parse(localStorage.getItem(catalogKey(slug))||'null');if(cached)setCatalog(cached)}catch{}loadCatalog()},[loadCatalog,slug]);
  useEffect(()=>{const online=()=>setOffline(false),offlineEvent=()=>setOffline(true);window.addEventListener('online',online);window.addEventListener('offline',offlineEvent);return()=>{window.removeEventListener('online',online);window.removeEventListener('offline',offlineEvent)}},[]);

  const syncQueue=useCallback(async()=>{
    if(!navigator.onLine||busy||syncLock.current||!queue.length)return;
    syncLock.current=true;
    setBusy(true);setError('');
    try{
      let pending=[...queue];
      while(pending.length){
        const job=pending[0];
        const result=await api('/api/staff/till/orders/',{method:'POST',body:JSON.stringify(job.payload)});
        if(job.payload.payment_method==='mpesa'&&result.payment_status==='pending'){
          setPaymentPrompt('An M-Pesa request for this order is already pending. Check the customer phone before retrying.');
          rememberPending({session_id:result.session_id,qr_code:result.qr_code,phone:job.payload.phone,status:'pending'});
        }else if(job.payload.payment_method==='mpesa'&&result.payment_status==='paid'){
          setPaymentPrompt('M-Pesa payment is confirmed.');
          if(result.receipt_url)setReceipts(old=>[result.receipt_url,...old]);
        }else if(job.payload.payment_method==='mpesa'){
          const payment=await api(`/api/table/${result.qr_code}/payments/mpesa/`,{method:'POST',body:JSON.stringify({phone:job.payload.phone})});
          setPaymentPrompt(payment.message||'M-Pesa payment request sent. Confirm on the customer phone before giving goods.');
          rememberPending({session_id:result.session_id,qr_code:result.qr_code,phone:job.payload.phone,status:'pending'});
        }else if(result.receipt_url){setReceipts(old=>[result.receipt_url,...old])}
        pending=pending.slice(1);persistQueue(pending);
        setNotice(job.payload.payment_method==='cash'?'Order saved and sent to the kitchen. Cash recorded.':result.payment_status==='paid'?'Order sent to the kitchen. M-Pesa payment is confirmed.':'Order sent to the kitchen. M-Pesa payment is pending confirmation.');
      }
      loadCatalog();
    }catch(problem){setError(problem.message);setNotice('Order remains saved on this device and will retry when you sync.')}
    finally{syncLock.current=false;setBusy(false)}
  },[busy,loadCatalog,persistQueue,queue,rememberPending]);
  useEffect(()=>{if(!offline&&queue.length)syncQueue()},[offline,queue.length,syncQueue]);

  useEffect(()=>{
    if(offline||!pendingPayments.length)return;
    let cancelled=false;
    const refreshPayments=async()=>{
      const updated=[];
      for(const payment of pendingPayments){
        try{
          const status=await api(`/api/staff/till/sessions/${payment.session_id}/`);
          if(cancelled)return;
          if(status.payment_status==='paid'){
            setPaymentPrompt('M-Pesa payment confirmed.');
            if(status.receipt_url)setReceipts(old=>old.includes(status.receipt_url)?old:[status.receipt_url,...old]);
          }else if(status.payment_status==='failed'){
            updated.push({...payment,status:'failed',message:status.payment_message});
          }else updated.push({...payment,status:status.payment_status||'pending'});
        }catch{updated.push(payment)}
      }
      if(!cancelled)persistPayments(updated);
    };
    refreshPayments();
    const timer=window.setInterval(refreshPayments,5000);
    return()=>{cancelled=true;window.clearInterval(timer)};
  },[offline,pendingPayments,persistPayments]);

  async function retryPayment(payment){
    setError('');setPaymentPrompt('');
    try{const response=await api(`/api/table/${payment.qr_code}/payments/mpesa/`,{method:'POST',body:JSON.stringify({phone:payment.phone})});setPaymentPrompt(response.message||'M-Pesa retry sent. Confirm the prompt on the customer phone.');persistPayments(pendingPayments.map(item=>item.session_id===payment.session_id?{...item,status:'pending',message:''}:item))}
    catch(problem){setError(problem.message)}
  }

  function addToQueue(){
    if(!catalog)return;
    if(mode==='dine_in'&&!tableId){setError('Choose a table for this dine-in order.');return}
    if(method==='mpesa'&&!phone.trim()){setError('Enter the customer’s M-Pesa phone number.');return}
    if(!cartItems.length){setError('Add at least one menu item.');return}
    const payload={client_order_id:newId(),service_mode:mode,table_id:mode==='dine_in'?Number(tableId):null,payment_method:method,phone:phone.trim(),items:cartItems,note};
    const job={payload,created_at:new Date().toISOString()};persistQueue([...queue,job]);setCart({});setNote('');setError('');setNotice(offline?'Saved on this device. It will reach the kitchen after internet returns.':'Sending order to the kitchen…');
  }
  function change(id,delta){setCart(old=>{const value=Math.max(0,Math.min(20,(old[id]||0)+delta));const next={...old};if(value)next[id]=value;else delete next[id];return next})}

  return <main className="board-wrap till-wrap"><p className="eyebrow">POINT OF SALE</p><div className="staff-board-heading"><div><h1>{catalog?.name||'Staff till'}</h1><p>Create counter, takeaway, or table orders. QR guest ordering remains available.</p></div><div className={`till-connection ${offline?'offline':''}`} role="status">{offline?'Offline · local queue active':'Online · ready to sync'}</div></div>
    {error&&<ErrorMessage message={error}/>}{notice&&<p className="till-notice" role="status">{notice}</p>}{paymentPrompt&&<p className="till-notice" role="status">{paymentPrompt}</p>}
    {queue.length>0&&<section className="till-queue" aria-live="polite"><div><strong>{queue.length} order{queue.length===1?'':'s'} waiting to sync</strong><p>Orders in this queue are not visible to the kitchen until the server confirms them.</p></div><button className="button" disabled={busy||offline} onClick={syncQueue}>{busy?'Syncing…':'Sync now'}</button></section>}
    {pendingPayments.length>0&&<section className="till-payments"><h2>M-Pesa payments</h2>{pendingPayments.map(payment=><article key={payment.session_id}><div><strong>Order session #{payment.session_id}</strong><p>{payment.status==='failed'?payment.message||'Payment failed. Retry the prompt or check the customer phone.':'Waiting for M-Pesa confirmation…'}</p></div>{payment.status==='failed'&&<button className="button" disabled={offline} onClick={()=>retryPayment(payment)}>Retry prompt</button>}</article>)}</section>}
    <section className="till-checkout panel"><h2>New order</h2><div className="till-controls"><label>Service<select value={mode} onChange={event=>setMode(event.target.value)}><option value="dine_in">Dine in</option><option value="takeaway">Takeaway</option></select></label>{mode==='dine_in'&&<label>Table<select value={tableId} onChange={event=>setTableId(event.target.value)}><option value="">Choose table</option>{(catalog?.tables||[]).map(table=><option key={table.id} value={table.id}>{table.label}</option>)}</select></label>}<label>Payment<select value={method} onChange={event=>setMethod(event.target.value)}><option value="cash">Cash</option><option value="mpesa">M-Pesa STK prompt</option></select></label>{method==='mpesa'&&<label>Customer M-Pesa number<input type="tel" inputMode="tel" autoComplete="tel" placeholder="0712345678" value={phone} onChange={event=>setPhone(event.target.value)}/></label>}</div>
      <div className="till-categories">{categories.map(value=><button className={category===value?'active':''} key={value} onClick={()=>setCategory(value)}>{value}</button>)}</div>
      <div className="till-layout"><section className="till-menu"><h3>Menu</h3><div className="till-items">{items.map(item=><article className="till-item" key={item.id}><div><strong>{item.name}</strong><span>KSh {item.price}</span>{item.stock_quantity!==null&&<small>{item.stock_quantity} in stock</small>}</div><button className="button" disabled={!item.available} onClick={()=>change(item.id,1)}>Add</button></article>)}{!items.length&&<p>No available menu items.</p>}</div></section><section className="till-cart"><h3>Current order</h3>{cartItems.map(row=>{const item=catalog.menu.find(product=>product.id===row.menu_item_id);return <div className="till-cart-row" key={row.menu_item_id}><span>{item.name}</span><div><button aria-label={`Remove one ${item.name}`} onClick={()=>change(item.id,-1)}>−</button><strong>{row.quantity}</strong><button aria-label={`Add one ${item.name}`} onClick={()=>change(item.id,1)}>+</button></div><strong>KSh {(Number(item.price)*row.quantity).toFixed(2)}</strong></div>})}{!cartItems.length&&<p className="muted">Choose items to build the order.</p>}<label>Order note<textarea value={note} maxLength={500} onChange={event=>setNote(event.target.value)} placeholder="Allergies or preparation notes"/></label><div className="till-total"><span>Total</span><strong>KSh {total.toFixed(2)}</strong></div><button className="button till-submit" disabled={!cartItems.length||busy} onClick={addToQueue}>{offline?'Save offline order':'Send order'}</button></section></div>
    </section>
    {receipts.length>0&&<section className="till-receipts"><h2>Receipts</h2>{receipts.map((url,index)=><a className="button" href={url} target="_blank" rel="noreferrer" key={`${url}-${index}`}>Open receipt {receipts.length-index}</a>)}</section>}
  </main>;
}
