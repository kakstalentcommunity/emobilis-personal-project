import json
from django.http import JsonResponse
def json_body(request):
    try:
        data=json.loads(request.body or '{}')
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise ValueError('Invalid JSON body')
    if not isinstance(data,dict):
        raise ValueError('The JSON body must be an object.')
    return data
def json_ok(data, status=200): return JsonResponse(data, status=status)
def json_error(message, status=400): return JsonResponse({'error':str(message)}, status=status)
