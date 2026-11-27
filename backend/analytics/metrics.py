from datetime import timedelta,datetime,time
from django.db.models import Sum,Count,Avg,F,ExpressionWrapper,DecimalField,DurationField
from django.db.models.functions import TruncDate,ExtractWeekDay,ExtractHour
from django.utils import timezone
from orders.models import Order,OrderItem,Payment
from tables.models import TableSession

def _orders(restaurant):
    q=Order.objects.all()
    return q if restaurant is None else q.filter(session__table__restaurant=restaurant)
def _order_items(restaurant):
    q=OrderItem.objects.all()
    return q if restaurant is None else q.filter(order__session__table__restaurant=restaurant)
def _payments(restaurant):
    q=Payment.objects.filter(status='paid')
    return q if restaurant is None else q.filter(session__table__restaurant=restaurant)

def _bounds(days):
    end=timezone.now();start=end-timedelta(days=days)
    return start,end
def _period_bounds(period):
    today=timezone.localdate()
    if period=='daily': start_day=today
    elif period=='weekly': start_day=today-timedelta(days=today.weekday())
    elif period=='monthly': start_day=today.replace(day=1)
    else: raise ValueError('Choose daily, weekly, or monthly.')
    next_day=today+timedelta(days=1)
    if period=='weekly': next_day=start_day+timedelta(days=7)
    elif period=='monthly': next_day=(start_day.replace(day=28)+timedelta(days=4)).replace(day=1)
    tz=timezone.get_current_timezone()
    return timezone.make_aware(datetime.combine(start_day,time.min),tz),timezone.make_aware(datetime.combine(next_day,time.min),tz),start_day,next_day
def overview(days,restaurant=None):
    start,end=_bounds(days); prev_start=start-timedelta(days=days)
    def stats(a,b):
        payments=_payments(restaurant).filter(created_at__gte=a,created_at__lt=b)
        revenue=payments.aggregate(value=Sum('amount'))['value'] or 0
        orders=_orders(restaurant).filter(created_at__gte=a,created_at__lt=b).exclude(status='cancelled')
        count=orders.count();prep=orders.exclude(ready_at=None).annotate(minutes=ExpressionWrapper(F('ready_at')-F('created_at'),output_field=DurationField())).aggregate(avg=Avg('minutes'))['avg']
        sessions=orders.values('session_id').distinct()
        guests=TableSession.objects.filter(id__in=sessions).aggregate(total=Sum('guests'))['total'] or 0
        return {'revenue':float(revenue),'orders':count,'average_order_value':float(revenue/count) if count else 0,'average_prep_minutes':prep.total_seconds()/60 if prep else 0,'revenue_per_guest':float(revenue/guests) if guests else 0}
    current=stats(start,end);previous=stats(prev_start,start)
    return {**current,'changes':{key:((current[key]-previous[key])/previous[key]*100 if previous[key] else 0) for key in current}}
def sales_by_day(days,restaurant=None):
    start,end=_bounds(days)
    values=_payments(restaurant).filter(created_at__gte=start,created_at__lt=end).annotate(day=TruncDate('created_at')).values('day').annotate(revenue=Sum('amount')).order_by('day')
    result={row['day']:row['revenue'] for row in values}
    return [{'day':(start.date()+timedelta(days=index)).isoformat(),'revenue':float(result.get(start.date()+timedelta(days=index),0))} for index in range(days)]
def period_report(period,restaurant=None):
    start,end,start_day,end_day=_period_bounds(period)
    payments=_payments(restaurant).filter(created_at__gte=start,created_at__lt=end)
    orders=_orders(restaurant).filter(created_at__gte=start,created_at__lt=end).exclude(status='cancelled')
    revenue=payments.aggregate(value=Sum('amount'))['value'] or 0
    count=orders.count()
    items=_order_items(restaurant).filter(order__created_at__gte=start,order__created_at__lt=end).exclude(order__status='cancelled').values('menu_item__name').annotate(units=Sum('quantity'),revenue=Sum(F('quantity')*F('unit_price'),output_field=DecimalField(max_digits=12,decimal_places=2))).order_by('-revenue')
    daily=[];day=start_day
    while day<end_day:
        day_start=timezone.make_aware(datetime.combine(day,time.min),timezone.get_current_timezone())
        day_end=day_start+timedelta(days=1)
        total=_payments(restaurant).filter(created_at__gte=day_start,created_at__lt=day_end).aggregate(value=Sum('amount'))['value'] or 0
        daily.append({'day':day.isoformat(),'revenue':float(total)})
        day+=timedelta(days=1)
    return {'period':period,'start':start_day.isoformat(),'end':(end_day-timedelta(days=1)).isoformat(),'revenue':float(revenue),'orders':count,'average_order_value':float(revenue/count) if count else 0,'items':list(items),'daily':daily}
def top_items(days,restaurant=None):
    start,end=_bounds(days)
    q=_order_items(restaurant).filter(order__created_at__gte=start,order__created_at__lt=end).exclude(order__status='cancelled').values('menu_item__id','menu_item__name').annotate(units=Sum('quantity'),revenue=Sum(F('quantity')*F('unit_price'),output_field=DecimalField(max_digits=12,decimal_places=2))).order_by('-units')
    return list(q)
def menu_matrix(days,restaurant=None):
    sold=top_items(days,restaurant); from menu.models import MenuItem
    rows=[]
    items=MenuItem.objects.all() if restaurant is None else MenuItem.objects.filter(category__restaurant=restaurant)
    for item in items:
        match=next((x for x in sold if x['menu_item__id']==item.id),None);units=match['units'] if match else 0
        rows.append({'id':item.id,'name':item.name,'units':units,'margin':float(item.price-item.cost_price),'revenue':float(match['revenue']) if match else 0})
    avg_units=sum(r['units'] for r in rows)/len(rows) if rows else 0;avg_margin=sum(r['margin'] for r in rows)/len(rows) if rows else 0
    for row in rows:row['quadrant']=('star' if row['units']>=avg_units and row['margin']>=avg_margin else 'plowhorse' if row['units']>=avg_units else 'puzzle' if row['margin']>=avg_margin else 'dog')
    return rows
def heatmap(days,restaurant=None):
    start,end=_bounds(days)
    rows=_orders(restaurant).filter(created_at__gte=start,created_at__lt=end).exclude(status='cancelled').annotate(weekday=ExtractWeekDay('created_at'),hour=ExtractHour('created_at')).values('weekday','hour').annotate(count=Count('id')).order_by('weekday','hour')
    return [{'weekday':row['weekday'],'hour':row['hour'],'count':row['count']} for row in rows]
def prep_times(days,restaurant=None):
    start,end=_bounds(days)
    q=_order_items(restaurant).filter(order__created_at__gte=start,order__created_at__lt=end,order__ready_at__isnull=False).exclude(order__status='cancelled').annotate(minutes=ExpressionWrapper(F('order__ready_at')-F('order__created_at'),output_field=DurationField())).values('menu_item__name').annotate(average=Avg('minutes'),units=Sum('quantity')).order_by('-average')
    return [{'name':x['menu_item__name'],'minutes':x['average'].total_seconds()/60 if x['average'] else 0,'units':x['units']} for x in q]
