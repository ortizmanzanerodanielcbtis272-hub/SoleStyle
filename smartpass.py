from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
from pymongo import ReturnDocument
from urllib.parse import urlparse
import re

ESTADOS = ('ACTIVO','UTILIZADO','VENCIDO','CANCELADO')
def ahora(): return datetime.now(timezone.utc)
def campos_pase(id, fecha):
    return dict(folio_publico='SOLE-'+str(id).upper(), qr_token=token_urlsafe(32), estado_pase='ACTIVO', pase_creado_en=fecha, pase_vence_en=fecha+timedelta(hours=48))
def actualizar_vencidos(pedidos):
    pedidos.update_many({'estado_pase':'ACTIVO','pase_vence_en':{'$lte':ahora()}},{'$set':{'estado_pase':'VENCIDO'}})
def validar(pedidos, valor, operador):
    valor=valor.strip()
    if valor.startswith(('https://','http://')): valor=urlparse(valor).path.rstrip('/').split('/')[-1]
    if re.fullmatch(r'SOLE-[0-9A-F]{24}',valor.upper()): filtro={'folio_publico':valor.upper()}
    elif re.fullmatch(r'[A-Za-z0-9_-]{43}',valor): filtro={'qr_token':valor}
    else: return {'estado':'NO ENCONTRADO'},404
    actualizar_vencidos(pedidos)
    t=ahora()
    p=pedidos.find_one_and_update({**filtro,'estado_pase':'ACTIVO','pase_vence_en':{'$gt':t}},{'$set':{'estado_pase':'UTILIZADO','validado_en':t,'validado_por':operador}},return_document=ReturnDocument.AFTER)
    if p: return {'estado':'ACEPTADO','folio':p['folio_publico']},200
    p=pedidos.find_one(filtro)
    return {'estado':p['estado_pase'] if p else 'NO ENCONTRADO'},409 if p else 404
