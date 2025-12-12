from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, jsonify, current_app
from flask_login import login_required, current_user
from extensions import db
from datetime import datetime
import os
import subprocess
import shutil
import gzip

backup_bp = Blueprint('backup', __name__, url_prefix='/backup')

# Diretório para armazenar backups
BACKUP_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'backups')

def get_backup_dir():
    """Retorna o diretório de backups, criando se não existir"""
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)
    return BACKUP_DIR

def get_db_config():
    """Obtém configurações do banco de dados da URI"""
    db_uri = current_app.config.get('SQLALCHEMY_DATABASE_URI', '')
    
    # Parse da URI: mysql+pymysql://user:password@host:port/database
    if 'mysql' in db_uri:
        # Remove o prefixo mysql+pymysql://
        uri_parts = db_uri.replace('mysql+pymysql://', '').replace('mysql://', '')
        
        # Separa user:password@host:port/database
        if '@' in uri_parts:
            auth, host_db = uri_parts.split('@', 1)
            if ':' in auth:
                user, password = auth.split(':', 1)
            else:
                user, password = auth, ''
            
            if '/' in host_db:
                host_port, database = host_db.split('/', 1)
                # Remove query string se houver
                if '?' in database:
                    database = database.split('?')[0]
                
                if ':' in host_port:
                    host, port = host_port.split(':', 1)
                else:
                    host, port = host_port, '3306'
                
                return {
                    'user': user,
                    'password': password,
                    'host': host,
                    'port': port,
                    'database': database
                }
    
    return None


@backup_bp.route('/')
@login_required
def index():
    """Lista todos os backups disponíveis"""
    if not current_user.is_admin():
        flash('Acesso negado. Apenas administradores podem acessar backups.', 'danger')
        return redirect(url_for('dashboard.index'))
    
    backup_dir = get_backup_dir()
    backups = []
    
    if os.path.exists(backup_dir):
        for filename in os.listdir(backup_dir):
            if filename.endswith('.sql') or filename.endswith('.sql.gz'):
                filepath = os.path.join(backup_dir, filename)
                stat = os.stat(filepath)
                backups.append({
                    'nome': filename,
                    'tamanho': format_size(stat.st_size),
                    'tamanho_bytes': stat.st_size,
                    'data_criacao': datetime.fromtimestamp(stat.st_mtime),
                    'comprimido': filename.endswith('.gz')
                })
    
    # Ordena por data de criação (mais recente primeiro)
    backups.sort(key=lambda x: x['data_criacao'], reverse=True)
    
    return render_template('backup/index.html', backups=backups)


@backup_bp.route('/criar', methods=['POST'])
@login_required
def criar():
    """Cria um novo backup do banco de dados"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('backup.index'))
    
    try:
        db_config = get_db_config()
        if not db_config:
            flash('Não foi possível obter configurações do banco de dados.', 'danger')
            return redirect(url_for('backup.index'))
        
        backup_dir = get_backup_dir()
        comprimir = request.form.get('comprimir', 'true') == 'true'
        
        # Nome do arquivo com timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"backup_{db_config['database']}_{timestamp}.sql"
        filepath = os.path.join(backup_dir, filename)
        
        # Comando mysqldump
        cmd = [
            'mysqldump',
            f"--host={db_config['host']}",
            f"--port={db_config['port']}",
            f"--user={db_config['user']}",
            f"--password={db_config['password']}",
            '--single-transaction',
            '--routines',
            '--triggers',
            '--add-drop-table',
            db_config['database']
        ]
        
        # Executa o mysqldump
        with open(filepath, 'w', encoding='utf-8') as f:
            result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True)
        
        if result.returncode != 0:
            # Se mysqldump falhou, tenta método alternativo com SQLAlchemy
            if os.path.exists(filepath):
                os.remove(filepath)
            
            # Backup alternativo usando SQLAlchemy
            filepath = criar_backup_sqlalchemy(db_config, backup_dir, timestamp)
            if not filepath:
                flash(f'Erro ao criar backup: mysqldump não disponível e backup alternativo falhou.', 'danger')
                return redirect(url_for('backup.index'))
            filename = os.path.basename(filepath)
        
        # Comprime se solicitado
        if comprimir and os.path.exists(filepath):
            with open(filepath, 'rb') as f_in:
                with gzip.open(filepath + '.gz', 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            os.remove(filepath)
            filename += '.gz'
        
        flash(f'Backup criado com sucesso: {filename}', 'success')
        
    except FileNotFoundError:
        # mysqldump não encontrado, tenta método alternativo
        try:
            db_config = get_db_config()
            backup_dir = get_backup_dir()
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filepath = criar_backup_sqlalchemy(db_config, backup_dir, timestamp)
            
            if filepath:
                comprimir = request.form.get('comprimir', 'true') == 'true'
                filename = os.path.basename(filepath)
                
                if comprimir:
                    with open(filepath, 'rb') as f_in:
                        with gzip.open(filepath + '.gz', 'wb') as f_out:
                            shutil.copyfileobj(f_in, f_out)
                    os.remove(filepath)
                    filename += '.gz'
                
                flash(f'Backup criado com sucesso (método alternativo): {filename}', 'success')
            else:
                flash('Erro ao criar backup: mysqldump não encontrado e método alternativo falhou.', 'danger')
        except Exception as e:
            flash(f'Erro ao criar backup: {str(e)}', 'danger')
    except Exception as e:
        flash(f'Erro ao criar backup: {str(e)}', 'danger')
    
    return redirect(url_for('backup.index'))


def criar_backup_sqlalchemy(db_config, backup_dir, timestamp):
    """Cria backup usando SQLAlchemy (método alternativo)"""
    try:
        filename = f"backup_{db_config['database']}_{timestamp}.sql"
        filepath = os.path.join(backup_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(f"-- Backup do banco de dados {db_config['database']}\n")
            f.write(f"-- Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"-- Método: SQLAlchemy Export\n\n")
            f.write(f"SET FOREIGN_KEY_CHECKS=0;\n\n")
            
            # Obtém todas as tabelas
            inspector = db.inspect(db.engine)
            tables = inspector.get_table_names()
            
            for table_name in tables:
                f.write(f"-- Estrutura da tabela `{table_name}`\n")
                f.write(f"DROP TABLE IF EXISTS `{table_name}`;\n")
                
                # Obtém CREATE TABLE
                result = db.session.execute(db.text(f"SHOW CREATE TABLE `{table_name}`"))
                row = result.fetchone()
                if row:
                    create_stmt = row[1]
                    f.write(f"{create_stmt};\n\n")
                
                # Obtém dados da tabela
                result = db.session.execute(db.text(f"SELECT * FROM `{table_name}`"))
                rows = result.fetchall()
                
                if rows:
                    columns = result.keys()
                    f.write(f"-- Dados da tabela `{table_name}`\n")
                    
                    for row in rows:
                        values = []
                        for val in row:
                            if val is None:
                                values.append('NULL')
                            elif isinstance(val, (int, float)):
                                values.append(str(val))
                            elif isinstance(val, datetime):
                                values.append(f"'{val.strftime('%Y-%m-%d %H:%M:%S')}'")
                            else:
                                # Escapa aspas simples
                                val_str = str(val).replace("'", "''").replace("\\", "\\\\")
                                values.append(f"'{val_str}'")
                        
                        f.write(f"INSERT INTO `{table_name}` VALUES ({', '.join(values)});\n")
                    f.write("\n")
            
            f.write("SET FOREIGN_KEY_CHECKS=1;\n")
        
        return filepath
    except Exception as e:
        print(f"Erro no backup SQLAlchemy: {e}")
        return None


@backup_bp.route('/download/<filename>')
@login_required
def download(filename):
    """Download de um arquivo de backup"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('backup.index'))
    
    # Sanitiza o nome do arquivo para evitar path traversal
    filename = os.path.basename(filename)
    filepath = os.path.join(get_backup_dir(), filename)
    
    if os.path.exists(filepath):
        return send_file(
            filepath,
            as_attachment=True,
            download_name=filename
        )
    else:
        flash('Arquivo de backup não encontrado.', 'danger')
        return redirect(url_for('backup.index'))


@backup_bp.route('/excluir/<filename>', methods=['POST'])
@login_required
def excluir(filename):
    """Exclui um arquivo de backup"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('backup.index'))
    
    # Sanitiza o nome do arquivo
    filename = os.path.basename(filename)
    filepath = os.path.join(get_backup_dir(), filename)
    
    if os.path.exists(filepath):
        try:
            os.remove(filepath)
            flash(f'Backup {filename} excluído com sucesso.', 'success')
        except Exception as e:
            flash(f'Erro ao excluir backup: {str(e)}', 'danger')
    else:
        flash('Arquivo de backup não encontrado.', 'danger')
    
    return redirect(url_for('backup.index'))


@backup_bp.route('/restaurar/<filename>', methods=['POST'])
@login_required
def restaurar(filename):
    """Restaura um backup do banco de dados"""
    if not current_user.is_admin():
        flash('Acesso negado.', 'danger')
        return redirect(url_for('backup.index'))
    
    # Sanitiza o nome do arquivo
    filename = os.path.basename(filename)
    filepath = os.path.join(get_backup_dir(), filename)
    
    if not os.path.exists(filepath):
        flash('Arquivo de backup não encontrado.', 'danger')
        return redirect(url_for('backup.index'))
    
    try:
        db_config = get_db_config()
        if not db_config:
            flash('Não foi possível obter configurações do banco de dados.', 'danger')
            return redirect(url_for('backup.index'))
        
        # Se for arquivo comprimido, descomprime primeiro
        temp_file = None
        if filename.endswith('.gz'):
            temp_file = filepath[:-3]  # Remove .gz
            with gzip.open(filepath, 'rb') as f_in:
                with open(temp_file, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            filepath = temp_file
        
        # Comando mysql para restaurar
        cmd = [
            'mysql',
            f"--host={db_config['host']}",
            f"--port={db_config['port']}",
            f"--user={db_config['user']}",
            f"--password={db_config['password']}",
            db_config['database']
        ]
        
        with open(filepath, 'r', encoding='utf-8') as f:
            result = subprocess.run(cmd, stdin=f, stderr=subprocess.PIPE, text=True)
        
        # Remove arquivo temporário se foi criado
        if temp_file and os.path.exists(temp_file):
            os.remove(temp_file)
        
        if result.returncode != 0:
            flash(f'Erro ao restaurar backup: {result.stderr}', 'danger')
        else:
            flash(f'Backup {filename} restaurado com sucesso!', 'success')
        
    except FileNotFoundError:
        flash('Comando mysql não encontrado. Certifique-se de que o MySQL está instalado e no PATH.', 'danger')
    except Exception as e:
        flash(f'Erro ao restaurar backup: {str(e)}', 'danger')
    
    return redirect(url_for('backup.index'))


def format_size(size_bytes):
    """Formata tamanho em bytes para formato legível"""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"
