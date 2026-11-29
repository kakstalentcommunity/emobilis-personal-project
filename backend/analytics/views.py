import csv
from django.http import HttpResponse
from django.shortcuts import render
from accounts.decorators import role_required
from accounts.tenancy import restaurant_for
from core.json import json_ok
from . import metrics
from .insights import generate_insights
from .metrics import period_report as build_period_report
@role_required('owner')
def dashboard(request):return render(request,'analytics/dashboard.html',{'restaurant':restaurant_for(request.user)})
def _days(request):
    try:return max(7,min(60,int(request.GET.get('days',30))))
    except ValueError:return 30
def endpoint(name):
    def view(request):
        data=(generate_insights if name=='insights' else getattr(metrics,name))(_days(request),restaurant_for(request.user))
        return json_ok({'results':data} if isinstance(data,list) else data)
    return role_required('owner',api=True)(view)
overview=endpoint('overview')
sales=endpoint('sales_by_day')
top=endpoint('top_items')
matrix=endpoint('menu_matrix')
heat=endpoint('heatmap')
prep=endpoint('prep_times')
insights=endpoint('insights')

@role_required('owner',api=True)
def report(request):
    period=request.GET.get('period','daily')
    try:data=build_period_report(period,restaurant_for(request.user))
    except ValueError as error:
        from django.http import JsonResponse
        return JsonResponse({'error':str(error)},status=400)
    return json_ok(data)

@role_required('owner')
def report_csv(request):
    period=request.GET.get('period','daily')
    try:data=build_period_report(period,restaurant_for(request.user))
    except ValueError as error:
        from django.http import HttpResponseBadRequest
        return HttpResponseBadRequest(str(error))
    response=HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition']=f'attachment; filename="tabletap-{period}-report-{data["start"]}.csv"'
    writer=csv.writer(response)
    writer.writerow(['TableTap sales report',period.title(),data['start'],data['end']])
    writer.writerow(['Revenue (KSh)',f'{data["revenue"]:.2f}'])
    writer.writerow(['Orders',data['orders']])
    writer.writerow([]);writer.writerow(['Daily sales']);writer.writerow(['Date','Revenue (KSh)'])
    for row in data['daily']:writer.writerow([row['day'],f'{row["revenue"]:.2f}'])
    writer.writerow([]);writer.writerow(['Items sold']);writer.writerow(['Dish','Units','Revenue (KSh)'])
    for row in data['items']:writer.writerow([row['menu_item__name'],row['units'],f'{row["revenue"]:.2f}'])
    return response
