import sys
import os
from sqlalchemy import text

project_root = os.path.dirname(os.path.dirname(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app import create_app
from extensions import db

app = create_app()

VIEW_SQL = '''
CREATE OR REPLACE VIEW usuarios AS
SELECT
  id AS id,
  name AS nome,
  email AS email,
  password AS senha,
  CASE
    WHEN role_id = 1 THEN 'Administrador'
    WHEN role_id = 2 THEN 'Tesoureiro'
    WHEN role_id = 3 THEN 'Secretaria'
    ELSE 'Membro'
  END AS perfil,
  CASE WHEN status = 'Ativo' THEN 1 ELSE 0 END AS ativo,
  created_at AS criado_em
FROM users;
'''

with app.app_context():
    try:
        with db.engine.begin() as conn:
            conn.exec_driver_sql(VIEW_SQL)
            count = conn.execute(text('SELECT COUNT(*) FROM usuarios')).scalar()
        print('View `usuarios` criada com sucesso. Registros na view:', count)
    except Exception as e:
        print('Erro criando view `usuarios`:', e)
        raise
