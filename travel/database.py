import psycopg2
import os
from urllib.parse import urlparse
from datetime import datetime
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()

DB_HOST = "localhost"
DB_USER = "postgres"
DB_PASSWORD = "yfnfkb1406"  
DB_PORT = "5432"
DB_NAME = "databasepr"

# def get_connection():
#     db_url = os.environ.get('DATABASE_URL')
#     result = urlparse(db_url)
#     conn = psycopg2.connect(
#         host=result.hostname,
#         database=result.path[1:], 
#         user=result.username,
#         password=result.password,
#         port=result.port,
#         cursor_factory=RealDictCursor 
#     )
#     return conn

def get_connection():
    try:
        db_url = os.environ.get('DATABASE_URL')
        
        if db_url:
            result = urlparse(db_url)
            conn = psycopg2.connect(
                host=result.hostname,
                database=result.path[1:],
                user=result.username,
                password=result.password,
                port=result.port,
                cursor_factory=RealDictCursor
            )
        else:
            conn = psycopg2.connect(
                host=DB_HOST,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
                port=DB_PORT,
                cursor_factory=RealDictCursor
            )
        
        return conn
    except Exception as e:
        print(f"[get_connection] ERROR: {e}")
        raise

def run_sql_file(filename):
    with open(filename, 'r', encoding='utf-8-sig') as f:
        sql = f.read()
    
    sql = sql.lstrip()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(sql)
    conn.commit()
    cursor.close()
    conn.close()
    print(f"SQL файл {filename} успешно выполнен")
    return True

def fetch_one(query, params=None):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                return cur.fetchone()
    except Exception as e:
        print(f"[fetch_one] ERROR: {e}")
        return None

def fetch_all(query, params=None):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                return cur.fetchall()
    except Exception as e:
        print(f"[fetch_all] ERROR: {e}")
        return []

def execute_query(query, params=None):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params or ())
                conn.commit()
                return True
    except Exception as e:
        print(f"[execute_query] ERROR: {e}")
        return False

def user_exists(login):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT user_id FROM users WHERE username = %s", (login,))
                return cur.fetchone() is not None
    except Exception as e:
        print(f"[user_exists] ERROR: {e}")
        return False

def add_user(full_name, city, login, password, email=None, birth_date=None, is_admin=False):
    try:
        if user_exists(login):
            return False
        plain_password = password 
        
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO users (full_name, city, username, password_hash, 
                                     contact_info, birth_date, is_admin)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (full_name, city or "", login, plain_password, email, birth_date, is_admin))
                conn.commit()
                return True
    except Exception as e:
        print(f"[add_user] ERROR: {e}")
        return False

def update_user_profile(user_id, full_name=None, city=None, email=None, birth_date=None):
    try:
        updates = []
        params = []
        
        if full_name is not None:
            updates.append("full_name = %s")
            params.append(full_name)
        
        if city is not None:
            updates.append("city = %s")
            params.append(city)
        
        if email is not None:
            updates.append("contact_info = %s")
            params.append(email)
        
        if birth_date is not None:
            updates.append("birth_date = %s")
            params.append(birth_date)
        
        if not updates:
            return False
        
        params.append(user_id)
        
        query = f"""
            UPDATE users 
            SET {', '.join(updates)}
            WHERE user_id = %s
        """
        
        return execute_query(query, params)
    except Exception as e:
        print(f"[update_user_profile] ERROR: {e}")
        return False

def check_user(login, password):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT password_hash FROM users WHERE username = %s", (login,))
                user = cur.fetchone()
                if not user:
                    return False
                return user["password_hash"] == password
    except Exception as e:
        print(f"[check_user] ERROR: {e}")
        return False

def get_user_by_login(login):
    return fetch_one("SELECT * FROM users WHERE username = %s", (login,))

def get_user_by_id(user_id):
    return fetch_one("SELECT * FROM users WHERE user_id = %s", (user_id,))

def is_user_admin(user_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT is_admin FROM users WHERE user_id = %s", (user_id,))
                result = cur.fetchone()
                return result["is_admin"] if result else False
    except Exception as e:
        print(f"[is_user_admin] ERROR: {e}")
        return False

def get_all_users_for_admin():
    return fetch_all("""
        SELECT user_id, full_name, username, city, contact_info, 
               birth_date, is_admin
        FROM users
        ORDER BY user_id DESC
    """)

def get_user_interests(user_id):
    return fetch_all("SELECT type_name FROM user_interests WHERE user_id = %s", (user_id,))

def add_user_interest(user_id, interest_type):
    return execute_query("INSERT INTO user_interests (user_id, type_name) VALUES (%s, %s) ON CONFLICT DO NOTHING", 
                        (user_id, interest_type))

def remove_user_interest(user_id, interest_type):
    return execute_query("DELETE FROM user_interests WHERE user_id = %s AND type_name = %s", 
                        (user_id, interest_type))

def get_all_vacation_types():
    return fetch_all("SELECT type_name FROM vacation_types ORDER BY type_name")

def get_all_cities():
    return fetch_all("SELECT city_name FROM cities ORDER BY city_name")

def get_trips(limit=12, offset=0):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT t.*, u.full_name as organizer_name,
                           COUNT(DISTINCT tp.user_id) as participants_count
                    FROM trips t
                    JOIN users u ON t.organizer_id = u.user_id
                    LEFT JOIN trip_participants tp ON t.trip_id = tp.trip_id
                    GROUP BY t.trip_id, u.full_name, u.user_id
                    ORDER BY t.start_date DESC
                    LIMIT %s OFFSET %s
                """, (limit, offset))
                return cur.fetchall()
    except Exception as e:
        print(f"[get_trips] ERROR: {e}")
        return []

def get_trip_by_id(trip_id):
    return fetch_one("""
        SELECT t.*, u.full_name as organizer_name, u.username as organizer_username
        FROM trips t
        JOIN users u ON t.organizer_id = u.user_id
        WHERE t.trip_id = %s
    """, (trip_id,))

def create_trip_db(title, seats_count, companion_requirements, start_date, end_date, organizer_id, status='planned'):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO trips (title, seats_count, companion_requirements, 
                                      status, start_date, end_date, organizer_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING trip_id
                """, (title, seats_count, companion_requirements, status, 
                      start_date, end_date, organizer_id))
                
                trip_id = cur.fetchone()['trip_id']
                conn.commit()
                return trip_id
    except Exception as e:
        print(f"[create_trip_db] ERROR: {e}")
        return None

def update_trip_info(trip_id, title=None, seats_count=None, companion_requirements=None, 
                     start_date=None, end_date=None, status=None):
    try:
        updates = []
        params = []
        
        if title is not None:
            updates.append("title = %s")
            params.append(title)
        
        if seats_count is not None:
            updates.append("seats_count = %s")
            params.append(seats_count)
        
        if companion_requirements is not None:
            updates.append("companion_requirements = %s")
            params.append(companion_requirements)
        
        if start_date is not None:
            updates.append("start_date = %s")
            params.append(start_date)
        
        if end_date is not None:
            updates.append("end_date = %s")
            params.append(end_date)
        
        if status is not None:
            updates.append("status = %s")
            params.append(status)
        
        if not updates:
            return False
        
        params.append(trip_id)
        
        query = f"""
            UPDATE trips 
            SET {', '.join(updates)}
            WHERE trip_id = %s
        """
        
        return execute_query(query, params)
    except Exception as e:
        print(f"[update_trip_info] ERROR: {e}")
        return False

def delete_trip(trip_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM reviews WHERE trip_id = %s", (trip_id,))
                cur.execute("DELETE FROM participant_applications WHERE trip_id = %s", (trip_id,))
                cur.execute("DELETE FROM trip_participants WHERE trip_id = %s", (trip_id,))
                cur.execute("DELETE FROM route_points WHERE trip_id = %s", (trip_id,))
                cur.execute("DELETE FROM trips WHERE trip_id = %s", (trip_id,))
                conn.commit()
                return True
    except Exception as e:
        print(f"[delete_trip] ERROR: {e}")
        if 'conn' in locals():
            conn.rollback()
        return False

def update_trip_status_db(trip_id, status):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE trips 
                    SET status = %s 
                    WHERE trip_id = %s
                    RETURNING trip_id
                """, (status, trip_id))
                conn.commit()
                return cur.fetchone() is not None
    except Exception as e:
        print(f"[update_trip_status_db] ERROR: {e}")
        return False


def get_trip_route_points(trip_id):
    return fetch_all("""
        SELECT point_number, city_name 
        FROM route_points 
        WHERE trip_id = %s 
        ORDER BY point_number
    """, (trip_id,))

def get_trip_participants(trip_id):
    return fetch_all("""
        SELECT u.user_id, u.full_name, u.username
        FROM trip_participants tp
        JOIN users u ON tp.user_id = u.user_id
        WHERE tp.trip_id = %s
        ORDER BY u.full_name
    """, (trip_id,))

def add_participant_to_trip_db(trip_id, user_id):
    return execute_query("""
        INSERT INTO trip_participants (trip_id, user_id)
        VALUES (%s, %s)
        ON CONFLICT (trip_id, user_id) DO NOTHING
    """, (trip_id, user_id))

def get_trip_applications(trip_id):
    return fetch_all("""
        SELECT pa.*, u.full_name, u.username
        FROM participant_applications pa
        JOIN users u ON pa.user_id = u.user_id
        WHERE pa.trip_id = %s
        ORDER BY pa.created_at DESC
    """, (trip_id,))

def apply_for_trip_db(trip_id, user_id, message=""):
    return execute_query("""
        INSERT INTO participant_applications (trip_id, user_id, message, status)
        VALUES (%s, %s, %s, 'pending')
        ON CONFLICT (trip_id, user_id) DO NOTHING
    """, (trip_id, user_id, message))

def update_application_status_db(application_id, status):
    return execute_query("""
        UPDATE participant_applications 
        SET status = %s 
        WHERE application_id = %s
    """, (status, application_id))

def get_organizer_applications(user_id):
    return fetch_all("""
        SELECT pa.*, t.title, u.full_name as applicant_name, u.username as applicant_username
        FROM participant_applications pa
        JOIN trips t ON pa.trip_id = t.trip_id
        JOIN users u ON pa.user_id = u.user_id
        WHERE t.organizer_id = %s AND pa.status = 'pending'
        ORDER BY pa.created_at DESC
    """, (user_id,))

def get_user_organized_trips(user_id):
    return fetch_all("""
        SELECT t.*, COUNT(DISTINCT tp.user_id) as participants_count
        FROM trips t
        LEFT JOIN trip_participants tp ON t.trip_id = tp.trip_id
        WHERE t.organizer_id = %s
        GROUP BY t.trip_id
        ORDER BY t.start_date DESC
    """, (user_id,))

def get_user_participated_trips(user_id):
    return fetch_all("""
        SELECT t.*, u.full_name as organizer_name
        FROM trips t
        JOIN trip_participants tp ON t.trip_id = tp.trip_id
        JOIN users u ON t.organizer_id = u.user_id
        WHERE tp.user_id = %s
        ORDER BY t.start_date DESC
    """, (user_id,))

def get_user_applications(user_id):
    return fetch_all("""
        SELECT pa.*, t.title, t.start_date, u.full_name as organizer_name
        FROM participant_applications pa
        JOIN trips t ON pa.trip_id = t.trip_id
        JOIN users u ON t.organizer_id = u.user_id
        WHERE pa.user_id = %s
        ORDER BY pa.created_at DESC
    """, (user_id,))

def get_trip_reviews(trip_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT r.*, u.full_name, u.username
                    FROM reviews r
                    JOIN users u ON r.user_id = u.user_id
                    WHERE r.trip_id = %s
                    ORDER BY r.created_at DESC
                """, (trip_id,))
                return cur.fetchall()
    except Exception as e:
        print(f"[get_trip_reviews] ERROR: {e}")
        return []

def add_review_db(trip_id, user_id, rating, text):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO reviews (trip_id, user_id, rating, text, created_at)
                    VALUES (%s, %s, %s, %s, now())
                    RETURNING review_id
                """, (trip_id, user_id, rating, text))
                conn.commit()
                return cur.fetchone() is not None
    except Exception as e:
        print(f"[add_review_db] ERROR: {e}")
        return False


def has_user_reviewed_trip(trip_id, user_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 1 FROM reviews 
                    WHERE trip_id = %s AND user_id = %s
                """, (trip_id, user_id))
                return cur.fetchone() is not None
    except Exception as e:
        print(f"[has_user_reviewed_trip] ERROR: {e}")
        return False

def can_user_review_trip(trip_id, user_id):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT 
                        t.status = 'completed' as trip_completed,
                        (EXISTS (
                            SELECT 1 FROM trip_participants tp 
                            WHERE tp.trip_id = t.trip_id AND tp.user_id = %s
                        ) OR t.organizer_id = %s) as was_participant,
                        EXISTS (
                            SELECT 1 FROM reviews r 
                            WHERE r.trip_id = t.trip_id AND r.user_id = %s
                        ) as already_reviewed,
                        t.organizer_id = %s as is_organizer
                    FROM trips t
                    WHERE t.trip_id = %s
                """, (user_id, user_id, user_id, user_id, trip_id))
                
                result = cur.fetchone()
                if not result:
                    return False
                
                return (result['trip_completed'] and 
                        result['was_participant'] and 
                        not result['already_reviewed'] and 
                        not result['is_organizer'])
                
    except Exception as e:
        print(f"[can_user_review_trip] ERROR: {e}")
        return False

def get_all_reviews_for_admin():
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT r.*, u.full_name as user_name, u.username,
                           t.title as trip_title, t.trip_id
                    FROM reviews r
                    JOIN users u ON r.user_id = u.user_id
                    JOIN trips t ON r.trip_id = t.trip_id
                    ORDER BY r.created_at DESC
                """)
                return cur.fetchall()
    except Exception as e:
        print(f"[get_all_reviews_for_admin] ERROR: {e}")
        return []