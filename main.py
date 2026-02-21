from dotenv import load_dotenv
from flask import Flask, request, redirect, url_for, session
from authlib.integrations.flask_client import OAuth
import secrets
from flask import jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
from datetime import datetime
import pymysql
import os

load_dotenv()

pymysql.install_as_MySQLdb()

DB_USER = os.getenv("DB_USER", "root")
DB_PASS = os.getenv("DB_PASS", "your_password")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "APISEC")

app = Flask(__name__)
oauth = OAuth(app)

print(secrets.token_hex(32))

google = oauth.register(
    "myApp",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'},
)


app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Ciwonsoko9926$@localhost:3306/APISEC'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False


db = SQLAlchemy(app)

class User(db.Model):
    __tablename__ = 'user'   # matches the table name you created
    Id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(200), nullable=True)
    email = db.Column(db.String(200), nullable=True)
    google_id = db.Column(db.String(200), nullable=True, unique=True)  # Add for OAuth
    profile_pic = db.Column(db.String(500), nullable=True)  # Add for profile picture
    created_at = db.Column(db.DateTime, default=datetime.utcnow) 

    def to_dict(self):
        return {
            "id": self.Id, 
            "name": self.name, 
            "email": self.email,
            "profile_pic": self.profile_pic,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
    
class Todo(db.Model):
    __tablename__ = 'todo'   # matches the table name you created
    task_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=True)
    done = db.Column(db.Boolean, default=True)
    date_created = db.Column(db.DateTime, default=datetime.utcnow, nullable=True)
    user_id = db.Column(db.Integer, nullable=True)

    def to_dict(self):
        return {"task_id": self.task_id, "title": self.title, "done": self.done, "date created": self.date_created , "user_id": self.user_id}

5
@app.route("/signup", methods=["POST"])
def signup():
    payload = request.get_json()
    
    if not payload or "name" not in payload or "email" not in payload:
        return jsonify({"error": "Name and email are required"}), 400
    
    email = payload["email"].strip().lower()
    name = payload["name"].strip()

    if not email or not "@" in email:
        return jsonify({"error": "Invalid email format"}), 400
    
    if not name:
        return jsonify({"error": "Name cannot be empty"}), 400
    
    try:
        # Check if user already exists (CRITICAL SECURITY CHECK)
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            return jsonify({
                "error": "User already exists",
                "message": "An account with this email already exists. Please login instead."
            }), 409 # 409 Conflict status code
    except Exception as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500
    
    new_user = User(
        name=payload["name"],
        email=payload["email"]
    )
    try:
        db.session.add(new_user)
        db.session.commit()
        return jsonify({"message": "User created successfully", "user": new_user.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        print(f"Database error during signup: {str(e)}")
        
        # Return generic error message (security best practice)
        return jsonify({
            "error": "Registration failed",
            "message": "Unable to complete registration. Please try again later."
        }), 500

@app.route("/login", methods=["GET"])
def login():
    redirect_uri = url_for('authorize', _external=True)
    return google.authorize_redirect(redirect_uri)

@app.route("/authorize", methods=["GET"])
def authorize():
    token = google.authorize_access_token()
    session['user'] = token

    userToken = session.get('user')
    userInfo = userToken['userinfo']
    

    try:
        token = google.authorize_access_token()
        user_info = token.get('userinfo')
        
        if not user_info:
            return jsonify({"error": "Failed to get user information"}), 400
        page = f'<h2>Hello {userInfo['given_name']}</h2>'
        page += '<p><strong>Your email:</strong></p>'
        page += f'<p>{userInfo['email']}</p>'
        return page
    except Exception as e:
        print(f"OAuth error: {str(e)}")

        
        email = user_info.get('email')
        name = user_info.get('name') or user_info.get('given_name', 'User')
        google_id = user_info.get('sub')
        profile_pic = user_info.get('picture')
        
        # Check if user exists
        user = User.query.filter_by(email=email).first()
        
        if not user:
            # Create new user from Google OAuth
            user = User(
                name=name,
                email=email,
                google_id=google_id,
                profile_pic=profile_pic
            )
            db.session.add(user)
            db.session.commit()
            print(f"✅ New user created: {email}")
        else:
            # Update existing user's Google info if needed
            if not user.google_id:
                user.google_id = google_id
            if not user.profile_pic:
                user.profile_pic = profile_pic
            db.session.commit()
            print(f"✅ Existing user logged in: {email}")
        
        # Store user info in session
        session['user'] = user.to_dict()
        session['user_id'] = user.Id


        page = f'''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Login Successful</title>
            <style>
                body {{ font-family: Arial, sans-serif; padding: 40px; text-align: center; }}
                .container {{ max-width: 600px; margin: 0 auto; }}
                .profile-pic {{ border-radius: 50%; width: 100px; height: 100px; }}
                .success {{ color: #28a745; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1 class="success">✅ Login Successful!</h1>
                <img src="{profile_pic}" alt="Profile" class="profile-pic">
                <h2>Welcome, {name}!</h2>
                <p><strong>Email:</strong> {email}</p>
                <p><strong>User ID:</strong> {user.Id}</p>
                <hr>
                <p><a href="/todos">View Your Todos</a> | <a href="/logout">Logout</a></p>
            </div>
        </body>
        </html>
        '''
        return page
        
    except Exception as e:
        print(f"OAuth error: {str(e)}")
        return jsonify({
            "error": "Authentication failed",
            "message": "Unable to complete Google login. Please try again."
        }), 500


@app.route("/todos", methods=["GET"])
def get_todos():
    todos = Todo.query.all()
    return jsonify({"todos": [t.to_dict() for t in todos]})


@app.route("/todos/<int:id>", methods=["GET"])
def get_todo(id):
    todo = db.session.get(Todo, id)
    if todo:
        return jsonify({"todo":todo.to_dict()})
    else:  
        return jsonify({"error": "Todo not found"}), 404    

@app.route("/todos", methods=["POST"])
def post_todo():
    payload = request.get_json()
    if not payload or "title" not in payload:
        return jsonify({"error": "Title is required"}), 400 
    
    new_todo = Todo(
        title=payload["title"],
        done=payload.get("done", False),
        user_id=payload.get("user_id")
    )
    try:
        db.session.add(new_todo)
        db.session.commit()
        return jsonify({"message": "Todo added successfully", "todo": new_todo.to_dict()}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Database error", "details":str(e)}), 500  
    
    

@app.route("/todos/<int:id>", methods=["PUT"])
def put_todo(id):
    todo_item = db.session.get(Todo, id)
    if not todo_item:
        return jsonify({"error": "Todo not found"}), 404
    
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    todo_item.title = data.get("title", todo_item.title)
    if "done" in data:
        todo_item.done = data["done"]
    if "user_id" in data:
        uid = data["user_id"]
        if uid is not None and not db.session.get(User, uid):
            return jsonify({"error": "User not found"}), 400
        todo_item.user_id = uid

    try:
        db.session.commit()
        return jsonify({"message": "Todo updated successfully", "todo": todo_item.to_dict()}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Database error", "details": str(e)}), 500
    
    
    
@app.route("/todos/<int:id>", methods=["DELETE"])
def delete_todo(id):
    todo = db.session.get(Todo, id)
    if not todo:
        return jsonify({"error": "Todo not found"}), 404
    
    try:
        db.session.delete(todo)
        db.session.commit()
        return jsonify({"message": "Todo deleted successfully"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": "Database error", "details": str(e)})



@app.before_request
def test_connection():
    try:
        db.session.execute(text('SELECT 1'))
        print("✅ Connected to MySQL successfully!")
    except Exception as e:
        print("❌ Connection failed:", e)


if __name__ == '__main__': 
    app.run(debug=True)