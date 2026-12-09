import React,{createContext,useContext,useEffect,useMemo,useRef,useState} from 'react';
import {api} from '../api/client.js';
import {EmptyState,ErrorMessage,Skeleton} from '../components/States.jsx';
import {OrderClock} from '../components/OrderClock.jsx';

const CartContext=createContext(null);
function CartProvider({children}){
  const [cart,setCart]=useState(()=>JSON.parse(sessionStorage.getItem('tabletap-cart')||'{}'));
  useEffect(()=>sessionStorage.setItem('tabletap-cart',JSON.stringify(cart)),[cart]);
  const value=useMemo(()=>({cart,setCart}),[cart]);
  return <CartContext.Provider value={value}>{children}</CartContext.Provider>;
}
function ItemCard({item}){
  const {cart,setCart}=useContext(CartContext);
  const [added,setAdded]=useState(false);const feedbackTimer=useRef(null);
  const responsivePhoto=item.image_url?.match(/^(.*\/)(image-[1-4])(?:-612)?\.(?:png|webp)$/);
  const photoSrcSet=responsivePhoto?`${responsivePhoto[1]}${responsivePhoto[2]}-320.webp 320w, ${responsivePhoto[1]}${responsivePhoto[2]}-612.webp 612w`:undefined;
  useEffect(()=>()=>clearTimeout(feedbackTimer.current),[]);
  function addItem(){
    setCart(current=>({...current,[item.id]:{...(current[item.id]||{item,quantity:0,note:''}),quantity:(current[item.id]?.quantity||0)+1}}));
    setAdded(true);clearTimeout(feedbackTimer.current);feedbackTimer.current=setTimeout(()=>setAdded(false),1400);
  }
  return <article className={`menu-item ${item.available?'':'unavailable'}`}>
    {item.image_url&&<img className="menu-item-photo" src={item.image_url} srcSet={photoSrcSet} sizes="(max-width: 760px) calc(100vw - 60px), (max-width: 1100px) 45vw, 420px" alt={item.name} loading="lazy" decoding="async"/>}
    <div className="menu-item-content"><h3>{item.name}</h3>{item.description&&<p>{item.description}</p>}
      {item.dietary&&<p><strong>Dietary:</strong> {item.dietary}</p>}{item.allergens&&<p><strong>Allergens:</strong> {item.allergens}</p>}
      <div className="menu-item-action"><strong>KSh {item.price}</strong>{item.available?<button className={`button ${added?'added-button':''}`} disabled={added} onClick={addItem} aria-live="polite">{added?'Added ✓':'Add to order'}</button>:<p><strong>Unavailable</strong></p>}</div>
    </div>
  </article>;
}
function DinerContent({config,menu}){
  const {cart,setCart}=useContext(CartContext);const [page,setPage]=useState('menu');
  const [orderNote,setOrderNote]=useState('');const [phone,setPhone]=useState('');const [customerName,setCustomerName]=useState('');
  const [error,setError]=useState('');const [busyAction,setBusyAction]=useState('');const [status,setStatus]=useState(null);const [liveMenu,setLiveMenu]=useState(menu);const [paymentMessage,setPaymentMessage]=useState('');const [feedbackType,setFeedbackType]=useState('comment');const [feedbackMessage,setFeedbackMessage]=useState('');const [employeeName,setEmployeeName]=useState('');const [feedbackNotice,setFeedbackNotice]=useState('');
  const total=Object.values(cart).reduce((sum,row)=>sum+Number(row.item.price)*row.quantity,0);
  const cartCount=Object.values(cart).reduce((sum,row)=>sum+row.quantity,0);
  async function loadOrders(){try{setStatus(await api(`/api/table/${config.qr}/orders/`));setError('');}catch(e){setError(e.message);}}
  async function refreshMenu(){try{const data=await api(`/api/menu/${config.qr}/`);setLiveMenu(data.items);}catch(e){setError(e.message);}}
  useEffect(()=>{if(config.landing)return;loadOrders();const timer=setInterval(loadOrders,4000);const menuTimer=setInterval(refreshMenu,20000);return()=>{clearInterval(timer);clearInterval(menuTimer);};},[]);
  async function place(){setBusyAction('order');setError('');try{await api(`/api/table/${config.qr}/orders/new/`,{method:'POST',body:JSON.stringify({items:Object.values(cart).filter(row=>row.quantity>0).map(row=>({menu_item_id:row.item.id,quantity:row.quantity,item_note:row.note})),note:orderNote,phone,customer_name:customerName})});setCart({});setPage('tracker');await loadOrders();}catch(e){setError(e.message);}finally{setBusyAction('');}}
  async function bill(){setBusyAction('bill');setError('');setPaymentMessage('');try{await api(`/api/table/${config.qr}/bill/`,{method:'POST',body:'{}'});await loadOrders();setPage('tracker');}catch(e){setError(e.message||'Could not request the bill. Please try again.');setPaymentMessage(e.message||'Could not request the bill. Please try again.');}finally{setBusyAction('');}}
  async function payMpesa(){setBusyAction('payment');setError('');setPaymentMessage('');try{const result=await api(`/api/table/${config.qr}/payments/mpesa/`,{method:'POST',body:JSON.stringify({phone})});setPaymentMessage(result.message||'M-Pesa accepted the request. Check the phone number entered above for an STK prompt.');await loadOrders();}catch(e){setPaymentMessage(e.message||'M-Pesa request failed. Please try again.');}finally{setBusyAction('');}}
  async function sendFeedback(event){event.preventDefault();setBusyAction('feedback');setError('');setFeedbackNotice('');try{const result=await api(`/api/table/${config.qr}/feedback/`,{method:'POST',body:JSON.stringify({feedback_type:feedbackType,message:feedbackMessage,employee_name:employeeName,customer_name:customerName})});setFeedbackNotice(result.message);setFeedbackMessage('');setEmployeeName('');}catch(e){setError(e.message);}finally{setBusyAction('');}}
  const categories=[...new Set(liveMenu.map(item=>item.category))];
  const venue=config.venueType||'restaurant';const isPub=['pub','club'].includes(venue);const isCafe=venue==='cafe';const isMixed=venue==='mixed';
  const ownerLanding=config.ownerLanding==='true';
  const heroTarget=config.landing?(ownerLanding?'/owner/menu/':'#venue-info'):'#menu-list';
  const heroAction=config.landing?(ownerLanding?'Manage Menu':'About Us'):'View Menu';
  const hero=(drinks=false)=><section className={`diner-hero diner-photo-hero ${drinks?'diner-hero-drinks':''}`}>
  <img className="diner-photo-backdrop" src={drinks?config.barBackground:config.restaurantBackground} alt="" aria-hidden="true" fetchPriority="high" decoding="async" onError={event=>event.currentTarget.classList.add('is-unavailable')}/>
  <div className="diner-hero-top">
    <a className="diner-hero-brand" href={config.landing?'#venue-info':'#menu-list'} aria-label={config.restaurant + " menu"}>
      {config.logo&&<img src={config.logo} alt=""/>}
      <span>{config.restaurant}</span>
    </a>
  </div>
  <div className="diner-hero-copy">
    <p className="diner-hero-kicker">{drinks?'GOOD DRINKS · GOOD COMPANY':'FRESH FOOD · WARM WELCOME'}</p>
    <h1>{drinks?'Good drinks. Good company.':'Eat good. Feel great.'}</h1>
    <p className="diner-restaurant-name">{config.restaurant}</p>
    <p>{drinks?'Your next round is just a click away.':'Your next order is just a click away.'}</p>
    <a className="button diner-hero-action" href={heroTarget}>{config.landing?heroAction:'Order now'} <span aria-hidden="true">→</span></a>
  </div>
</section>;
  const cafeLayout=<section className="cafe-layout"><section className="cafe-hero"><div className="cafe-top"><span className="cafe-mark">{config.logo&&<img src={config.logo} alt=""/>}<span>{config.restaurant}</span></span><a className="cafe-reserve" href={heroTarget}>{config.landing?heroAction:'View Menu'}</a></div><div className="cafe-copy"><p>MADE FRESH EVERY DAY</p><h1>Good Coffee, Made With Care</h1><span>Enjoy freshly prepared coffee and a warm place to relax.</span><a href={heroTarget}>{config.landing?heroAction:'View Menu'}</a></div><div className="cafe-cup" aria-hidden="true"><span/><b>{config.restaurant}</b></div></section><section className="cafe-previews"><h2>Popular Drinks</h2><div className="cafe-preview-grid">{(categories.length?categories.slice(0,3):['Espresso Coffee','Chocolate Coffee','Cappuccino']).map((category,index)=><article key={category}><span className={`cafe-preview-cup cup-${index+1}`} aria-hidden="true">☕</span><strong>{category}</strong></article>)}</div></section><section className="cafe-interior"><h2>Our Cafe</h2><div><article><span>FRESHLY MADE · EVERY DAY</span><strong>A comfortable place to relax</strong></article><article><span>GOOD COFFEE · FRIENDLY SERVICE</span><strong>Your favorite drink, made fresh</strong></article></div></section></section>;
  if(config.landing)return <main className="diner-wrap diner-glass-theme venue-landing">{isCafe?cafeLayout:hero(isPub)}<section id="venue-info" className="venue-landing-action"><h2>{config.restaurant}</h2><p>{ownerLanding?(venue==='cafe'?'A little pause, made just for you.':'Your business is ready to welcome guests.'): 'To order, scan the QR code at your table.'}</p>{ownerLanding&&<a className="button" href="/owner/menu/">Manage menu</a>}</section></main>;
  return <main className="diner-wrap diner-glass-theme">{isCafe?cafeLayout:hero(isPub)}<div id="menu-list"><nav className="menu-tabs"><button className={page==='menu'?'active':''} aria-current={page==='menu'?'page':undefined} onClick={()=>setPage('menu')}>Menu</button><button className={page==='cart'?'active':''} aria-current={page==='cart'?'page':undefined} onClick={()=>setPage('cart')}>View order ({cartCount})</button><button className={page==='tracker'?'active':''} aria-current={page==='tracker'?'page':undefined} onClick={()=>setPage('tracker')}>Track order &amp; pay</button></nav>
    {page==='menu'&&cartCount>0&&<div className="cart-next-step"><div><strong>{cartCount} {cartCount===1?'item':'items'} in your order</strong><span>KSh {total.toFixed(2)}</span></div><button className="button" onClick={()=>setPage('cart')}>View order and continue</button></div>}
    {error&&<ErrorMessage message={error} retry={loadOrders}/>}
    {page==='menu'&&<>{categories.map(category=><section key={category} className="section-gap"><h2>{category}</h2><div className="item-grid">{liveMenu.filter(item=>item.category===category).map(item=><ItemCard key={item.id} item={item}/>)}</div></section>)}{!liveMenu.length&&<EmptyState>This venue has not added any items yet.</EmptyState>}</>}
    {page==='cart'&&<section className="section-gap"><h2>Your order</h2>{Object.values(cart).map(row=><article className="order-card" key={row.item.id}><div className="row-between"><strong>{row.item.name}</strong><strong>KSh {Number(row.item.price)*row.quantity}</strong></div><div className="quantity-controls"><button aria-label="Decrease quantity" onClick={()=>setCart({...cart,[row.item.id]:{...row,quantity:Math.max(0,row.quantity-1)}})}>−</button><span>{row.quantity}</span><button aria-label="Increase quantity" onClick={()=>setCart({...cart,[row.item.id]:{...row,quantity:row.quantity+1}})}>+</button><label>Note <input value={row.note} onChange={e=>setCart({...cart,[row.item.id]:{...row,note:e.target.value}})}/></label></div></article>)}
      {!Object.keys(cart).length&&<EmptyState>Your order is empty.</EmptyState>}<label>Order note<textarea value={orderNote} onChange={e=>setOrderNote(e.target.value)}/></label>
      <label>Name (optional)<input value={customerName} onChange={e=>setCustomerName(e.target.value)} /></label><label>Phone for order history and rewards (optional)<input inputMode="tel" placeholder="0712345678" value={phone} onChange={e=>setPhone(e.target.value)} /></label>
      <p>Total <strong>KSh {total.toFixed(2)}</strong></p><button className="button" disabled={Boolean(busyAction)||!total} onClick={place}>{busyAction==='order'?'Placing order…':'Place order'}</button></section>}
    {page==='tracker'&&<section className="section-gap"><h2>Your table</h2>{status?.orders?.map(order=><article className="order-card" key={order.id}><div className="row-between"><h3>Order #{order.id}</h3><span className="badge complete">{order.status}</span></div><p>Time since order: <OrderClock createdAt={order.created_at}/></p><div className="status-steps">{['received','preparing','ready','served'].map(step=><span key={step} className={`status-step ${['received','preparing','ready','served'].indexOf(order.status)>=['received','preparing','ready','served'].indexOf(step)?'active':''}`}>{step}</span>)}</div><ul>{order.items.map((item,index)=><li key={index}>{item.quantity} × {item.name}</li>)}</ul></article>)}
      {!status?.orders?.length&&<EmptyState>No orders yet. Choose something delicious from the menu.</EmptyState>}<p>Estimated wait: {status?.wait_minutes||0} min · Session total: KSh {status?.total||'0.00'}</p>{status?.loyalty_points>0&&<p>Loyalty balance: <strong>{status.loyalty_points} points</strong></p>}{status?.payment_status==='pending'&&<p className="diner-payment-notice" role="status">{status.payment_message||'Waiting for M-Pesa confirmation. Keep this page open; it refreshes automatically.'}</p>}{status?.payment_status==='failed'&&<p className="diner-payment-error" role="alert">{status.payment_message||'M-Pesa did not complete the payment. Check the phone number and try again.'}</p>}{status?.payment_status==='paid'&&<p role="status">Payment received. Thank you!</p>}
      {status?.receipt_url&&<p><a className="button" href={status.receipt_url}>View your digital receipt</a></p>}
      <button className="button" onClick={bill} disabled={Boolean(busyAction)||status?.session_status==='awaiting_payment'}>{busyAction==='bill'?'Requesting bill…':status?.session_status==='awaiting_payment'?'Bill requested':'Request bill'}</button>
      {status?.session_status==='awaiting_payment'&&<div className="section-gap"><label>M-Pesa phone number<input inputMode="tel" placeholder="0712345678" value={phone} onChange={e=>setPhone(e.target.value)}/></label><button className="button" disabled={Boolean(busyAction)||!phone} onClick={payMpesa}>{busyAction==='payment'?'Sending M-Pesa prompt…':'Pay with M-Pesa'}</button>{paymentMessage&&<p className={/failed|error|could not|unable|invalid|rejected|missing/i.test(paymentMessage)?'diner-payment-error':'diner-payment-notice'} role="alert">{paymentMessage}</p>}</div>}
      <form className="section-gap diner-feedback" onSubmit={sendFeedback}><h2>Talk to the owner</h2><p>Send a comment or complaint, or recognize a team member who made your visit special.</p><label>Feedback type<select value={feedbackType} onChange={e=>setFeedbackType(e.target.value)}><option value="comment">Comment</option><option value="complaint">Complaint</option><option value="praise">Praise a staff member</option></select></label>{feedbackType==='praise'&&<label>Staff member (optional)<input maxLength="100" value={employeeName} onChange={e=>setEmployeeName(e.target.value)}/></label>}<label>Your message<textarea required maxLength="1200" value={feedbackMessage} onChange={e=>setFeedbackMessage(e.target.value)} /></label><button className="button" disabled={Boolean(busyAction)||!feedbackMessage.trim()}>{busyAction==='feedback'?'Sending feedback…':'Send privately to owner'}</button>{feedbackNotice&&<p className="diner-success" role="status">{feedbackNotice}</p>}</form>
    </section>}
    </div></main>;
}
export default function DinerApp({config}){const root=document.getElementById('menu');const menu=JSON.parse(document.getElementById('diner-menu')?.textContent||'[]');const venueConfig={...config,restaurantBackground:root?.dataset.restaurantBackground,barBackground:root?.dataset.barBackground,venueType:root?.dataset.venueType||'restaurant',sections:(root?.dataset.sections||'').split('|').filter(Boolean)};return <CartProvider><DinerContent config={venueConfig} menu={menu}/></CartProvider>;}
