"""
Google Sheets連携モジュール
TodoデータをGoogle スプレッドシートに保存・取得するためのハンドラー
"""

import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
import os

class SheetsHandler:
    def __init__(self, credentials_file='credentials.json', spreadsheet_name='TodoApp'):
        """
        Google Sheets APIへの接続を初期化
        
        Args:
            credentials_file: Google APIの認証情報JSONファイルパス
            spreadsheet_name: 使用するスプレッドシート名
        """
        self.credentials_file = credentials_file
        self.spreadsheet_name = spreadsheet_name
        self.client = None
        self.sheet = None
        self._connect()
    
    def _connect(self):
        """Google Sheets APIに接続"""
        scope = [
            'https://spreadsheets.google.com/feeds',
            'https://www.googleapis.com/auth/drive'
        ]
        
        try:
            creds = ServiceAccountCredentials.from_json_keyfile_name(
                self.credentials_file, scope
            )
            self.client = gspread.authorize(creds)
            
            # スプレッドシートを名前で開く
            spreadsheet = self.client.open(self.spreadsheet_name)
            self.sheet = spreadsheet.sheet1
            
            # ヘッダーが存在しない場合は作成
            self._ensure_headers()
            
        except gspread.SpreadsheetNotFound:
            raise Exception(
                f"スプレッドシート '{self.spreadsheet_name}' が見つかりません。"
            )
        except Exception as e:
            print(f"Google Sheets接続エラー: {e}")
            raise
    
    def _ensure_headers(self):
        """スプレッドシートにヘッダー行を設定"""
        headers = ['ID', 'タイトル', '内容', '期日', '作成日時', '更新日時', '完了', '完了日時']
        
        # 既存のヘッダーを確認
        try:
            existing_headers = self.sheet.row_values(1)
            if not existing_headers or len(existing_headers) < len(headers):
                self.sheet.update('A1:H1', [headers])
        except:
            self.sheet.update('A1:H1', [headers])
    
    def _generate_id(self):
        """新しいTodoのIDを生成"""
        all_records = self.get_all_todos()
        if not all_records:
            return 1
        
        max_id = max(int(record['id']) for record in all_records)
        return max_id + 1
    
    def get_all_todos(self, include_completed=True):
        """
        全てのTodoを取得
        
        Args:
            include_completed: 完了済みTodoを含めるか
        
        Returns:
            list: Todoデータのリスト
        """
        try:
            records = self.sheet.get_all_records()
            todos = []
            for record in records:
                is_completed = str(record.get('完了', '')).upper() == 'TRUE'
                
                if not include_completed and is_completed:
                    continue
                
                todos.append({
                    'id': str(record.get('ID', '')),
                    'title': record.get('タイトル', ''),
                    'content': record.get('内容', ''),
                    'due_date': record.get('期日', ''),
                    'created_at': record.get('作成日時', ''),
                    'updated_at': record.get('更新日時', ''),
                    'completed': is_completed,
                    'completed_at': record.get('完了日時', '')
                })
            return todos
        except Exception as e:
            print(f"データ取得エラー: {e}")
            return []
    
    def get_active_todos(self):
        """未完了のTodoのみ取得（期日が近い順にソート）"""
        all_todos = self.get_all_todos(include_completed=True)
        active = [todo for todo in all_todos if not todo['completed']]
        
        # 期日が近い順にソート（期日なしは最後）
        def sort_key(todo):
            due_date = todo.get('due_date', '')
            if not due_date:
                return '9999-99-99'  # 期日なしは最後
            return due_date
        
        return sorted(active, key=sort_key)
    
    def get_completed_todos(self):
        """完了済みのTodoのみ取得（完了日時が新しい順にソート）"""
        all_todos = self.get_all_todos(include_completed=True)
        completed = [todo for todo in all_todos if todo['completed']]
        
        # 完了日時が新しい順にソート
        def sort_key(todo):
            completed_at = todo.get('completed_at', '')
            if not completed_at:
                return '0000-00-00'
            return completed_at
        
        return sorted(completed, key=sort_key, reverse=True)
    
    def get_todo_by_id(self, todo_id):
        """
        IDでTodoを取得
        
        Args:
            todo_id: TodoのID
            
        Returns:
            dict or None: Todoデータ
        """
        todos = self.get_all_todos(include_completed=True)
        for todo in todos:
            if todo['id'] == str(todo_id):
                return todo
        return None
    
    def _find_row_by_id(self, todo_id):
        """IDからスプレッドシートの行番号を取得"""
        try:
            cell = self.sheet.find(str(todo_id), in_column=1)
            return cell.row if cell else None
        except:
            return None
    
    def add_todo(self, title, content, due_date):
        """
        新しいTodoを追加
        
        Args:
            title: タイトル
            content: 内容
            due_date: 期日
            
        Returns:
            dict: 追加したTodoデータ
        """
        try:
            new_id = self._generate_id()
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # 完了フラグは初期状態でFALSE、完了日時は空
            new_row = [new_id, title, content, due_date, now, now, 'FALSE', '']
            self.sheet.append_row(new_row)
            
            return {
                'id': str(new_id),
                'title': title,
                'content': content,
                'due_date': due_date,
                'created_at': now,
                'updated_at': now,
                'completed': False,
                'completed_at': ''
            }
        except Exception as e:
            print(f"Todo追加エラー: {e}")
            raise
    
    def update_todo(self, todo_id, title, content, due_date):
        """
        Todoを更新
        
        Args:
            todo_id: TodoのID
            title: 新しいタイトル
            content: 新しい内容
            due_date: 新しい期日
            
        Returns:
            dict or None: 更新したTodoデータ
        """
        try:
            row_num = self._find_row_by_id(todo_id)
            if not row_num:
                return None
            
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # 該当行を更新（ID以外）
            self.sheet.update(f'B{row_num}:D{row_num}', [[title, content, due_date]])
            self.sheet.update(f'F{row_num}', [[now]])
            
            # 作成日時を取得
            created_at = self.sheet.cell(row_num, 5).value
            
            return {
                'id': str(todo_id),
                'title': title,
                'content': content,
                'due_date': due_date,
                'created_at': created_at,
                'updated_at': now
            }
        except Exception as e:
            print(f"Todo更新エラー: {e}")
            raise
    
    def delete_todo(self, todo_id):
        """
        Todoを削除
        
        Args:
            todo_id: TodoのID
            
        Returns:
            bool: 削除成功したかどうか
        """
        try:
            row_num = self._find_row_by_id(todo_id)
            if not row_num:
                return False
            
            self.sheet.delete_rows(row_num)
            return True
        except Exception as e:
            print(f"Todo削除エラー: {e}")
            return False
    
    def toggle_complete(self, todo_id):
        """
        Todoの完了状態を切り替え
        
        Args:
            todo_id: TodoのID
            
        Returns:
            dict or None: 更新後のTodoデータ
        """
        try:
            row_num = self._find_row_by_id(todo_id)
            if not row_num:
                return None
            
            # 現在の完了状態を取得
            current_status = self.sheet.cell(row_num, 7).value
            is_completed = str(current_status).upper() == 'TRUE'
            
            # 状態を反転
            new_status = 'FALSE' if is_completed else 'TRUE'
            completed_at = '' if is_completed else datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # 完了フラグと完了日時を更新
            self.sheet.update(f'G{row_num}:H{row_num}', [[new_status, completed_at]])
            
            # 更新日時も更新
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            self.sheet.update(f'F{row_num}', [[now]])
            
            # 更新後のデータを取得して返す
            return self.get_todo_by_id(todo_id)
        except Exception as e:
            print(f"完了状態切り替えエラー: {e}")
            raise

