from dotenv import load_dotenv
import os

# Força o load do .env antes de importar a app
load_dotenv(override=True)

# Imprime a URI do banco para debug
database_uri = f"mysql+pymysql://{os.getenv('DATABASE_USER', 'root')}:{os.getenv('DATABASE_PASSWORD', '')}@{os.getenv('DATABASE_HOST', '127.0.0.1')}:{os.getenv('DATABASE_PORT', '3308')}/{os.getenv('DATABASE_NAME', 'gestaomevam_db')}?charset=utf8mb4"
print(f"DATABASE_URI: {database_uri}")
print("-" * 60)

from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)
