"""
Todo リスト Web アプリケーション
Flask + Google Sheets
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from sheets_handler import SheetsHandler
from dotenv import load_dotenv
from datetime import datetime
import os

# 環境変数の読み込み
load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-here')

# テンプレートでdatetime.nowを使えるようにする
@app.context_processor
def inject_now():
    return {'now': datetime.now}

# Google Sheets ハンドラーの初期化
sheets = None

def get_sheets_handler():
    """遅延初期化でSheetsHandlerを取得"""
    global sheets
    if sheets is None:
        credentials_file = os.environ.get('GOOGLE_CREDENTIALS_FILE', 'credentials.json')
        spreadsheet_name = os.environ.get('SPREADSHEET_NAME', 'TodoApp')
        sheets = SheetsHandler(credentials_file, spreadsheet_name)
    return sheets


@app.route('/')
def index():
    """Todoリスト一覧ページ"""
    try:
        handler = get_sheets_handler()
        
        # クエリパラメータを取得
        search_query = request.args.get('q', '').strip()
        filter_type = request.args.get('filter', 'all')
        
        active_todos = handler.get_active_todos()
        completed_todos = handler.get_completed_todos()
        
        today = datetime.now().strftime('%Y-%m-%d')
        
        # キーワード検索
        if search_query:
            search_lower = search_query.lower()
            active_todos = [
                todo for todo in active_todos
                if search_lower in todo['title'].lower() or search_lower in todo['content'].lower()
            ]
            completed_todos = [
                todo for todo in completed_todos
                if search_lower in todo['title'].lower() or search_lower in todo['content'].lower()
            ]
        
        # フィルタリング
        if filter_type == 'active':
            # 未完了のみ（完了済みを非表示）
            completed_todos = []
        elif filter_type == 'today':
            # 今日が期日のもの
            active_todos = [todo for todo in active_todos if todo.get('due_date') == today]
            completed_todos = []
        elif filter_type == 'overdue':
            # 期限切れのみ
            active_todos = [todo for todo in active_todos if todo.get('due_date') and todo['due_date'] < today]
            completed_todos = []
        
        return render_template(
            'index.html',
            active_todos=active_todos,
            completed_todos=completed_todos,
            search_query=search_query,
            filter_type=filter_type
        )
    except Exception as e:
        flash(f'データの取得に失敗しました: {str(e)}', 'error')
        return render_template('index.html', active_todos=[], completed_todos=[], search_query='', filter_type='all')


@app.route('/add', methods=['GET', 'POST'])
def add_todo():
    """Todo追加ページ"""
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        due_date = request.form.get('due_date', '').strip()
        
        # バリデーション
        if not title:
            flash('タイトルを入力してください', 'error')
            return render_template('add.html', title=title, content=content, due_date=due_date)
        
        try:
            handler = get_sheets_handler()
            handler.add_todo(title, content, due_date)
            flash('Todoを追加しました', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            flash(f'Todoの追加に失敗しました: {str(e)}', 'error')
            return render_template('add.html', title=title, content=content, due_date=due_date)
    
    return render_template('add.html')


@app.route('/edit/<todo_id>', methods=['GET', 'POST'])
def edit_todo(todo_id):
    """Todo編集ページ"""
    handler = get_sheets_handler()
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        content = request.form.get('content', '').strip()
        due_date = request.form.get('due_date', '').strip()
        
        # バリデーション
        if not title:
            flash('タイトルを入力してください', 'error')
            return render_template('edit.html', todo={
                'id': todo_id,
                'title': title,
                'content': content,
                'due_date': due_date
            })
        
        try:
            result = handler.update_todo(todo_id, title, content, due_date)
            if result:
                flash('Todoを更新しました', 'success')
                return redirect(url_for('index'))
            else:
                flash('Todoが見つかりませんでした', 'error')
                return redirect(url_for('index'))
        except Exception as e:
            flash(f'Todoの更新に失敗しました: {str(e)}', 'error')
            return render_template('edit.html', todo={
                'id': todo_id,
                'title': title,
                'content': content,
                'due_date': due_date
            })
    
    # GETリクエスト: 既存のTodoを取得
    try:
        todo = handler.get_todo_by_id(todo_id)
        if not todo:
            flash('Todoが見つかりませんでした', 'error')
            return redirect(url_for('index'))
        return render_template('edit.html', todo=todo)
    except Exception as e:
        flash(f'データの取得に失敗しました: {str(e)}', 'error')
        return redirect(url_for('index'))


@app.route('/delete/<todo_id>', methods=['POST'])
def delete_todo(todo_id):
    """Todoを削除"""
    try:
        handler = get_sheets_handler()
        if handler.delete_todo(todo_id):
            flash('Todoを削除しました', 'success')
        else:
            flash('Todoが見つかりませんでした', 'error')
    except Exception as e:
        flash(f'Todoの削除に失敗しました: {str(e)}', 'error')
    
    return redirect(url_for('index'))


@app.route('/toggle/<todo_id>', methods=['POST'])
def toggle_todo(todo_id):
    """Todoの完了状態を切り替え"""
    try:
        handler = get_sheets_handler()
        result = handler.toggle_complete(todo_id)
        if result:
            if result['completed']:
                flash('Todoを完了にしました', 'success')
            else:
                flash('Todoを未完了に戻しました', 'success')
        else:
            flash('Todoが見つかりませんでした', 'error')
    except Exception as e:
        flash(f'状態の切り替えに失敗しました: {str(e)}', 'error')
    
    return redirect(url_for('index'))


@app.route('/api/todos', methods=['GET'])
def api_get_todos():
    """API: 全Todoを取得"""
    try:
        handler = get_sheets_handler()
        todos = handler.get_all_todos()
        return jsonify({'status': 'success', 'data': todos})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

