from fastapi import APIRouter, Query
from contextlib import closing
from app.core.database import get_connection
router=APIRouter(tags=['Network'])

@router.get('/areas')
def areas():
    with closing(get_connection()) as db:
        return [dict(r) for r in db.execute('SELECT * FROM areas')]

@router.get('/stops')
def stops(q:str='',area_id:int|None=None,limit:int=Query(50,ge=1,le=5000)):
    with closing(get_connection()) as db:
        return [dict(r) for r in db.execute('SELECT * FROM stops WHERE stop_name LIKE ? AND (CAST(? AS INT) IS NULL OR area_id=?) ORDER BY stop_name, stop_id OFFSET 0 ROWS FETCH NEXT ? ROWS ONLY',('%'+q+'%',area_id,area_id,limit))]

@router.get('/lines')
def lines():
    with closing(get_connection()) as db:
        return [dict(r) for r in db.execute('SELECT * FROM transport_lines')]
