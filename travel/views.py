from datetime import datetime, date, timedelta
from flask import *
from travel import app
from .database import *

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'login' not in session:
            return redirect("/")
        return f(*args, **kwargs)
    return decorated

@app.context_processor
def utility_processor():
    def get_user_by_login_template(login):
        return get_user_by_login(login)
    
    def get_trip_participants_template(trip_id):
        return get_trip_participants(trip_id)
    
    def get_trip_applications_template(trip_id):
        return get_trip_applications(trip_id)
    
    def get_user_applications_template(user_id):
        return get_user_applications(user_id)
    
    def get_trip_reviews_template(trip_id):
        return get_trip_reviews(trip_id)
    
    return dict(
        get_user_by_login=get_user_by_login_template,
        get_trip_participants=get_trip_participants_template,
        get_trip_applications=get_trip_applications_template,
        get_user_applications=get_user_applications_template,
        get_trip_reviews=get_trip_reviews_template
    )

@app.route('/')
@app.route('/home')
def home():
    trips = get_trips(limit=6)
    return render_template('index.html', trips=trips)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')

    login_input = request.form.get("login", "").strip()
    password_input = request.form.get("password", "").strip()
    
    if check_user(login_input, password_input):
        session['login'] = login_input
        return redirect("/cabinet")
    else:
        flash("Неверный логин или пароль!", "error")
        return render_template('login.html') 

@app.route('/logout')
def logout():
    session.clear()
    return redirect("/")

@app.route("/register", methods=["GET", "POST"])
def register():
    
    if request.method == 'GET':
        return render_template("register.html")

    full_name = request.form.get("full_name", "").strip()
    login_input = request.form.get("login", "").strip()
    password = request.form.get("password", "").strip()
    email = request.form.get("email", "").strip()
    
    if not (full_name and login_input and password):
        flash("Заполните все поля!")
        return render_template("register.html")
    
    try:
        success = add_user(full_name, "", login_input, password, email) 
        if success:
            flash("Успешно зарегистрирован!")
            return redirect("/login")
        else:
            flash("Логин уже занят!")
    except Exception as e:
        flash(f"Ошибка: {str(e)}")
    
    return render_template("register.html")

@app.route("/cabinet")
@login_required
def cabinet():
    login = session["login"]
    user = get_user_by_login(login)
    
    if not user:
        flash("Пользователь не найден", "error")
        return redirect("/")

    is_admin = user["is_admin"]
    user_id = user["user_id"]

    if not is_admin:
        tab = request.args.get("tab", "my_trips")
        
        if tab == "my_trips":
            organized_trips = get_user_organized_trips(user_id)
            participated_trips = get_user_participated_trips(user_id)
            
            return render_template(
                "cabinet.html",
                role="traveler",
                tab=tab,
                user=user,
                organized_trips=organized_trips,
                participated_trips=participated_trips
            )
        
        elif tab == "applications":
            user_applications = get_user_applications(user_id)
            trip_applications = get_organizer_applications(user_id)
            
            return render_template(
                "cabinet.html",
                role="traveler",
                tab=tab,
                user=user, 
                user_applications=user_applications,
                trip_applications=trip_applications
            )
        
        elif tab == "profile":
            interests = get_user_interests(user_id)
            vacation_types = get_all_vacation_types()
            cities = get_all_cities()
            
            return render_template(
                "cabinet.html",
                role="traveler",
                tab=tab,
                user=user,
                interests=interests,
                vacation_types=vacation_types,
                cities=cities
            )
        
        else:
            return render_template(
                "cabinet.html",
                role="traveler",
                tab="my_trips",
                user=user, 
                organized_trips=[],
                participated_trips=[]
            )
    
    else:
        tab = request.args.get("tab", "users")
        
        if tab == "users":
            users_list = get_all_users_for_admin()
            return render_template(
                "cabinet.html",
                role="admin",
                tab=tab,
                user=user,
                users_list=users_list
            )
        
        elif tab == "trips":
            trips_list = get_trips(limit=50)
            return render_template(
                "cabinet.html",
                role="admin",
                tab=tab,
                user=user,
                trips_list=trips_list
            )
        
        elif tab == "reviews":  
            reviews_list = get_all_reviews_for_admin()
            return render_template(
                "cabinet.html",
                role="admin",
                tab=tab,
                user=user,
                reviews_list=reviews_list
            )
        
        elif tab == "statistics":
            total_users = fetch_one("SELECT COUNT(*) as count FROM users")['count']
            total_trips = fetch_one("SELECT COUNT(*) as count FROM trips")['count']
            active_trips = fetch_one("SELECT COUNT(*) as count FROM trips WHERE status = 'active'")['count']
            total_reviews = fetch_one("SELECT COUNT(*) as count FROM reviews")['count']
            
            return render_template(
                "cabinet.html",
                role="admin",
                tab=tab,
                user=user,
                total_users=total_users,
                total_trips=total_trips,
                active_trips=active_trips,
                total_reviews=total_reviews
            )
        
        else:
            return render_template(
                "cabinet.html",
                role="admin",
                tab="users",
                user=user,
                users_list=[]
            )

@app.route("/profile/update", methods=["POST"])
@login_required
def update_profile():
    user = get_user_by_login(session['login'])
    
    if not user:
        flash("Пользователь не найден", "error")
        return redirect("/cabinet?tab=profile")
    
    full_name = request.form.get("full_name", "").strip()
    city = request.form.get("city", "").strip()
    email = request.form.get("email", "").strip()
    birth_date_str = request.form.get("birth_date", "")

    if not full_name:
        flash("Имя не может быть пустым", "error")
        return redirect("/cabinet?tab=profile")
    
    birth_date = None
    if birth_date_str:
        try:
            birth_date = datetime.strptime(birth_date_str, '%Y-%m-%d').date()
        except ValueError:
            flash("Некорректный формат даты", "error")
            return redirect("/cabinet?tab=profile")
    
    success = update_user_profile(
        user_id=user['user_id'],
        full_name=full_name,
        city=city,
        email=email,
        birth_date=birth_date
    )
    
    if success:
        flash("Профиль успешно обновлен!", "success")
    else:
        flash("Ошибка при обновлении профиля", "error")
    
    return redirect("/cabinet?tab=profile")

@app.route("/trips")
def trips_list():
    """Список всех поездок"""
    page = request.args.get('page', 1, type=int)
    limit = 12
    offset = (page - 1) * limit

    trips = get_trips(limit=limit, offset=offset)
    
    return render_template(
        "trips_list.html",
        trips=trips,
        page=page
    )

@app.route("/trip/<int:trip_id>/update_status", methods=["POST"])
@login_required
def update_trip_status(trip_id):
    user = get_user_by_login(session['login'])
    if not user:
        flash("Пользователь не найден", "error")
        return redirect("/cabinet?tab=my_trips")
    
    new_status = request.form.get("status")
    if not new_status or new_status not in ['active', 'completed', 'cancelled']:
        flash("Некорректный статус", "error")
        return redirect("/cabinet?tab=my_trips")
    
    trip = get_trip_by_id(trip_id)
    if not trip:
        flash("Поездка не найдена", "error")
        return redirect("/cabinet?tab=my_trips")
    
    if trip['organizer_id'] != user['user_id']:
        flash("Вы не являетесь организатором этой поездки", "error")
        return redirect("/cabinet?tab=my_trips")
    
    current_status = trip['status']
    
    valid_transitions = {
        'planned': ['active', 'cancelled'],
        'active': ['completed', 'cancelled'],
        'completed': [],  
        'cancelled': []  
    }
    
    if current_status not in valid_transitions:
        flash(f"Текущий статус '{current_status}' не поддерживает изменение", "error")
        return redirect("/cabinet?tab=my_trips")
    
    if new_status not in valid_transitions[current_status]:
        flash(f"Нельзя изменить статус с '{current_status}' на '{new_status}'", "error")
        return redirect("/cabinet?tab=my_trips")
    
    if update_trip_status_db(trip_id, new_status):
        status_messages = {
            'completed': 'Поездка завершена. Теперь участники могут оставить отзывы.',
            'cancelled': 'Поездка отменена.',
            'active': 'Поездка активирована.'
        }
        flash(status_messages.get(new_status, f"Статус изменен на '{new_status}'"), "success")
    else:
        flash("Ошибка при обновлении статуса", "error")
    
    return redirect("/cabinet?tab=my_trips")

@app.route("/trip/create", methods=["GET", "POST"])
@login_required
def create_trip():
    cities = get_all_cities()
    
    if request.method == 'GET':
        return render_template("create_trip.html", cities=cities or [])

    title = request.form.get("title", "").strip()
    seats_count = request.form.get("seats_count", "1")
    companion_requirements = request.form.get("companion_requirements", "").strip()
    start_date_str = request.form.get("start_date", "")
    end_date_str = request.form.get("end_date", "")

    if not title:
        flash("Введите название поездки!")
        return render_template("create_trip.html", cities=cities or [])
    
    if not start_date_str:
        flash("Выберите дату начала!")
        return render_template("create_trip.html", cities=cities or [])
    
    if len(title) > 100:
        flash("Название слишком длинное (макс. 100 символов)!")
        return render_template("create_trip.html", cities=cities or [])
    
    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
        today = datetime.now().date()
        
        if start_date < today:
            flash("Дата начала должна быть в будущем!")
            return render_template("create_trip.html", cities=cities or [])
        
        if end_date_str:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            if end_date < start_date:
                flash("Дата окончания должна быть позже даты начала!")
                return render_template("create_trip.html", cities=cities or [])
        
        seats = int(seats_count)
        if seats <= 0:
            flash("Количество мест должно быть больше 0!")
            return render_template("create_trip.html", cities=cities or [])
        if seats > 50: 
            flash("Максимум 50 мест в поездке!")
            return render_template("create_trip.html", cities=cities or [])

        route_points = 0
        for key in request.form:
            if key.startswith('city_') and request.form[key].strip():
                route_points += 1
        
        if route_points == 0:
            flash("Добавьте хотя бы один пункт маршрута!")
            return render_template("create_trip.html", cities=cities or [])
 
        user = get_user_by_login(session['login'])
        if not user:
            flash("Пользователь не найден!")
            return redirect("/login")
        
        trip_id = create_trip_db(
            title=title,
            seats_count=seats,
            companion_requirements=companion_requirements,
            start_date=start_date_str,
            end_date=end_date_str if end_date_str else None,
            organizer_id=user['user_id']
        )
        
        if trip_id:
            route_points_added = add_route_points(trip_id, request.form)
            flash(f"Поездка '{title}' создана! Добавлено {route_points_added} пунктов маршрута.")
            return redirect(f"/trip/{trip_id}")
        else:
            flash("Ошибка при создании поездки")
            
    except ValueError as e:
        if 'time data' in str(e):
            flash("Некорректный формат даты!")
        else:
            flash("Некорректные данные!")
    except Exception as e:
        flash(f"Ошибка: {str(e)}")
    
    return render_template("create_trip.html", cities=cities or [])

@app.route("/trip/<int:trip_id>/edit", methods=["GET"])
@login_required
def edit_trip(trip_id):
    user = get_user_by_login(session['login'])
    if not user:
        flash("Пользователь не найден", "error")
        return redirect("/cabinet?tab=my_trips")

    trip = get_trip_by_id(trip_id)
    if not trip:
        flash("Поездка не найдена", "error")
        return redirect("/cabinet?tab=my_trips")
    
    if trip['organizer_id'] != user['user_id']:
        flash("Вы не являетесь организатором этой поездки", "error")
        return redirect("/cabinet?tab=my_trips")
    
    if trip['status'] in ['active', 'completed', 'cancelled']:
        flash("Нельзя редактировать активную, завершенную или отмененную поездку", "error")
        return redirect(f"/trip/{trip_id}")
    
    cities = get_all_cities()
    route_points = get_trip_route_points(trip_id)
    
    return render_template("edit_trip.html", 
                         trip=trip, 
                         cities=cities or [], 
                         route_points=route_points)

@app.route("/trip/<int:trip_id>/update", methods=["POST"])
@login_required
def update_trip(trip_id):
    user = get_user_by_login(session['login'])
    if not user:
        flash("Пользователь не найден", "error")
        return redirect("/cabinet?tab=my_trips")

    trip = get_trip_by_id(trip_id)
    if not trip:
        flash("Поездка не найдена", "error")
        return redirect("/cabinet?tab=my_trips")
    
    if trip['organizer_id'] != user['user_id']:
        flash("Вы не являетесь организатором этой поездки", "error")
        return redirect("/cabinet?tab=my_trips")
    
    if trip['status'] in ['active', 'completed', 'cancelled']:
        flash("Нельзя редактировать активную, завершенную или отмененную поездку", "error")
        return redirect(f"/trip/{trip_id}")
    
    title = request.form.get("title", "").strip()
    seats_count = request.form.get("seats_count", "1")
    companion_requirements = request.form.get("companion_requirements", "").strip()
    start_date_str = request.form.get("start_date", "")
    end_date_str = request.form.get("end_date", "")
    
    if not title or not start_date_str:
        flash("Заполните название и дату начала!", "error")
        return redirect(f"/trip/{trip_id}/edit")
    
    try:
        seats = int(seats_count)
        if seats <= 0:
            flash("Количество мест должно быть больше 0!", "error")
            return redirect(f"/trip/{trip_id}/edit")
        
        success = update_trip_info(
            trip_id=trip_id,
            title=title,
            seats_count=seats,
            companion_requirements=companion_requirements,
            start_date=start_date_str,
            end_date=end_date_str if end_date_str else None
        )
        
        if success:
            execute_query("DELETE FROM route_points WHERE trip_id = %s", (trip_id,))

            route_points_added = 0
            for key, value in request.form.items():
                if key.startswith('city_') and value:
                    try:
                        point_number = int(key.split('_')[1])
                        city_name = value.strip()
                        
                        if city_name:  
                            add_route_point_to_db(trip_id, point_number, city_name)
                            route_points_added += 1
                    except (ValueError, IndexError):
                        continue
            
            flash(f"Поездка '{title}' успешно обновлена! Добавлено {route_points_added} пунктов маршрута.", "success")
            return redirect(f"/trip/{trip_id}")
        else:
            flash("Ошибка при обновлении поездки", "error")
            return redirect(f"/trip/{trip_id}/edit")
            
    except ValueError:
        flash("Некорректное количество мест!", "error")
        return redirect(f"/trip/{trip_id}/edit")
    except Exception as e:
        flash(f"Ошибка: {str(e)}", "error")
        return redirect(f"/trip/{trip_id}/edit")
@app.route("/trip/<int:trip_id>/apply", methods=["POST"])
@login_required
def apply_for_trip(trip_id):
    message = request.form.get("message", "").strip()

    user = get_user_by_login(session['login'])
    
    trip = get_trip_by_id(trip_id)
    if not trip:
        flash("Поездка не найдена.", "error")
        return redirect("/trips")

    if trip['status'] in ['completed', 'cancelled']:
        status_message = {
            'completed': 'завершена',
            'cancelled': 'отменена'
        }
        flash(f"Эта поездка уже {status_message[trip['status']]}. Заявки не принимаются.", "error")
        return redirect(f"/trip/{trip_id}")
    
    if trip['organizer_id'] == user['user_id']:
        flash("Вы не можете подать заявку на свою поездку.", "error")
        return redirect(f"/trip/{trip_id}")

    success = apply_for_trip_db(trip_id, user['user_id'], message)
    
    if success:
        flash("Заявка успешно отправлена!", "success")
    else:
        flash("Вы уже подали заявку на эту поездку.", "warning")
    
    return redirect(f"/trip/{trip_id}")

@app.route("/application/<int:application_id>/approve", methods=["POST"])
@login_required
def approve_application(application_id):
    user = get_user_by_login(session['login'])

    application = fetch_one("SELECT * FROM participant_applications WHERE application_id = %s", (application_id,))
    if not application:
        flash("Заявка не найдена.", "error")
        return redirect("/cabinet?tab=applications")

    trip = get_trip_by_id(application['trip_id'])
    if trip['organizer_id'] != user['user_id']:
        flash("У вас нет прав для обработки этой заявки.", "error")
        return redirect("/cabinet?tab=applications")

    participants = get_trip_participants(application['trip_id'])
    if len(participants) >= trip['seats_count']:
        flash("В поездке нет свободных мест.", "error")
        return redirect("/cabinet?tab=applications")

    if update_application_status_db(application_id, 'approved'):
        if add_participant_to_trip_db(application['trip_id'], application['user_id']):
            flash("Заявка одобрена, пользователь добавлен в поездку.", "success")
        else:
            flash("Ошибка при добавлении участника.", "error")
    else:
        flash("Ошибка при обновлении статуса заявки.", "error")
    
    return redirect("/cabinet?tab=applications")

@app.route("/application/<int:application_id>/reject", methods=["POST"])
@login_required
def reject_application(application_id):
    user = get_user_by_login(session['login'])

    application = fetch_one("SELECT * FROM participant_applications WHERE application_id = %s", (application_id,))
    if not application:
        flash("Заявка не найдена.", "error")
        return redirect("/cabinet?tab=applications")

    trip = get_trip_by_id(application['trip_id'])
    if trip['organizer_id'] != user['user_id']:
        flash("У вас нет прав для обработки этой заявки.", "error")
        return redirect("/cabinet?tab=applications")

    if update_application_status_db(application_id, 'rejected'):
        flash("Заявка отклонена.", "success")
    else:
        flash("Ошибка при обновлении статуса заявки.", "error")
    
    return redirect("/cabinet?tab=applications")

@app.route("/profile/add_interest", methods=["POST"])
@login_required
def add_interest():
    interest_type = request.form.get("interest_type", "").strip()
    
    if not interest_type:
        flash("Выберите интерес.", "error")
        return redirect("/cabinet?tab=profile")
    
    user = get_user_by_login(session['login'])
    
    if add_user_interest(user['user_id'], interest_type):
        flash("Интерес успешно добавлен!", "success")
    else:
        flash("Ошибка при добавлении интереса.", "error")
    
    return redirect("/cabinet?tab=profile")

@app.route("/profile/remove_interest", methods=["POST"])
@login_required
def remove_interest():
    interest_type = request.form.get("interest_type", "").strip()
    
    if not interest_type:
        flash("Выберите интерес.", "error")
        return redirect("/cabinet?tab=profile")
    
    user = get_user_by_login(session['login'])
    
    if remove_user_interest(user['user_id'], interest_type):
        flash("Интерес удален.", "success")
    else:
        flash("Ошибка при удалении интереса.", "error")
    
    return redirect("/cabinet?tab=profile")

@app.route("/admin/delete_user", methods=["POST"])
@login_required
def admin_delete_user():
    user = get_user_by_login(session['login'])
    if not user or not user['is_admin']:
        flash("Доступ запрещён.", "error")
        return redirect("/cabinet")
    
    user_id = request.form.get("user_id", type=int)
    
    if not user_id:
        flash("Не указан пользователь.", "error")
        return redirect("/cabinet?tab=users")

    if user_id == user['user_id']:
        flash("Вы не можете удалить себя.", "error")
        return redirect("/cabinet?tab=users")
    
    if execute_query("DELETE FROM users WHERE user_id = %s", (user_id,)):
        flash("Пользователь удален.", "success")
    else:
        flash("Ошибка при удалении пользователя.", "error")
    
    return redirect("/cabinet?tab=users")

@app.route("/admin/update_trip_status", methods=["POST"])
@login_required
def admin_update_trip_status():

    user = get_user_by_login(session['login'])
    if not user or not user['is_admin']:
        flash("Доступ запрещён.", "error")
        return redirect("/cabinet")
    
    trip_id = request.form.get("trip_id", type=int)
    status = request.form.get("status", "")
    
    if not trip_id or not status:
        flash("Не указаны необходимые данные.", "error")
        return redirect("/cabinet?tab=trips")
    
    if status not in ['planned', 'active', 'completed', 'cancelled']:
        flash("Неверный статус.", "error")
        return redirect("/cabinet?tab=trips")
    
    if update_trip_status_db(trip_id, status):
        flash("Статус поездки обновлен.", "success")
    else:
        flash("Ошибка при обновлении статуса.", "error")
    
    return redirect("/cabinet?tab=trips")

app.add_url_rule('/', endpoint='index', view_func=home)

def add_route_points(trip_id, form_data):
    try:
        points_added = 0

        for key, value in form_data.items():
            if key.startswith('city_') and value:  
                try:
                    point_number = int(key.split('_')[1]) 
                    city_name = value.strip()
                
                    success = add_route_point_to_db(
                        trip_id=trip_id,
                        point_number=point_number,
                        city_name=city_name
                    )
                    
                    if success:
                        points_added += 1
                        
                except (ValueError, IndexError):
                    continue
        
        return points_added
        
    except Exception as e:
        print(f"Ошибка при добавлении пунктов маршрута: {e}")
        return 0



def add_route_point_to_db(trip_id, point_number, city_name):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO route_points (point_number, trip_id, city_name)
                    VALUES (%s, %s, %s)
                """, (point_number, trip_id, city_name))
                conn.commit()
                return True
    except Exception as e:
        print(f"[add_route_point_to_db] ERROR: {e}")
        return False

@app.route("/trip/<int:trip_id>")
def trip_detail(trip_id):
    trip = get_trip_by_id(trip_id)
    
    if not trip:
        flash("Поездка не найдена")
        return redirect("/cabinet")
    organizer = fetch_one("SELECT username, full_name FROM users WHERE user_id = %s", (trip['organizer_id'],))
    
    route_points = get_trip_route_points(trip_id)

    participants = get_trip_participants(trip_id)
    reviews = get_trip_reviews(trip_id)
    
    can_review = False
    has_reviewed = False
    
    if 'login' in session:
        user = get_user_by_login(session['login'])
        if user:
            user_id = user['user_id']
            can_review = can_user_review_trip(trip_id, user_id)
            has_reviewed = has_user_reviewed_trip(trip_id, user_id)
    
    return render_template(
        "trip_detail.html",
        trip=trip,
        organizer=organizer or {'username': 'Неизвестно', 'full_name': 'Неизвестно'},
        route_points=route_points,
        participants=participants,
        reviews=reviews,
        can_review=can_review,
        has_reviewed=has_reviewed
    )

@app.route("/trip/<int:trip_id>/add_review", methods=["POST"])
@login_required
def add_review(trip_id):
    user = get_user_by_login(session['login'])
    if not user:
        flash("Пользователь не найден", "error")
        return redirect(f"/trip/{trip_id}")

    rating = request.form.get("rating", type=int)
    text = request.form.get("text", "").strip()
    
    if not rating or rating < 1 or rating > 5:
        flash("Оценка должна быть от 1 до 5", "error")
        return redirect(f"/trip/{trip_id}")
    
    trip = get_trip_by_id(trip_id)
    if not trip:
        flash("Поездка не найдена", "error")
        return redirect("/cabinet?tab=my_trips")

    if not can_user_review_trip(trip_id, user['user_id']):
        flash("Вы не можете оставить отзыв на эту поездку", "error")
        return redirect(f"/trip/{trip_id}")
    
    if add_review_db(trip_id, user['user_id'], rating, text):
        flash("Отзыв успешно добавлен!", "success")
    else:
        flash("Ошибка при добавлении отзыва", "error")
    
    return redirect(f"/trip/{trip_id}")

@app.route("/review/<int:review_id>/delete", methods=["POST"])
@login_required
def delete_review(review_id):
    user = get_user_by_login(session['login'])
    if not user:
        flash("Пользователь не найден", "error")
        return redirect("/cabinet")

    review = fetch_one("SELECT * FROM reviews WHERE review_id = %s", (review_id,))
    if not review:
        flash("Отзыв не найден", "error")
        return redirect("/cabinet")

    if review['user_id'] != user['user_id'] and not user['is_admin']:
        flash("У вас нет прав для удаления этого отзыва", "error")
        return redirect(f"/trip/{review['trip_id']}")

    if execute_query("DELETE FROM reviews WHERE review_id = %s", (review_id,)):
        flash("Отзыв удален", "success")
    else:
        flash("Ошибка при удалении отзыва", "error")
    
    return redirect(f"/trip/{review['trip_id']}")


@app.route("/admin/trip/delete", methods=["POST"])
@login_required
def admin_delete_trip():
    user = get_user_by_login(session['login'])
    if not user or not user['is_admin']:
        flash("Доступ запрещён.", "error")
        return redirect("/cabinet")
    
    trip_id = request.form.get("trip_id", type=int)
    
    if not trip_id:
        flash("Не указана поездка.", "error")
        return redirect("/cabinet?tab=trips")
    
    trip = get_trip_by_id(trip_id)
    if not trip:
        flash("Поездка не найдена.", "error")
        return redirect("/cabinet?tab=trips")

    if delete_trip(trip_id):
        flash(f"Поездка '{trip['title']}' успешно удалена.", "success")
    else:
        flash("Ошибка при удалении поездки.", "error")
    
    return redirect("/cabinet?tab=trips")

@app.route("/admin/review/delete", methods=["POST"])
@login_required
def admin_delete_review():
    user = get_user_by_login(session['login'])
    if not user or not user['is_admin']:
        flash("Доступ запрещён.", "error")
        return redirect("/cabinet")
    
    review_id = request.form.get("review_id", type=int)
    
    if not review_id:
        flash("Не указан отзыв.", "error")
        return redirect("/cabinet")

    review = fetch_one("SELECT * FROM reviews WHERE review_id = %s", (review_id,))
    if not review:
        flash("Отзыв не найден.", "error")
        return redirect("/cabinet")

    if execute_query("DELETE FROM reviews WHERE review_id = %s", (review_id,)):
        flash("Отзыв успешно удалён.", "success")
    else:
        flash("Ошибка при удалении отзыва.", "error")
    
    return redirect("/cabinet")

@app.route("/admin/reviews")
@login_required
def admin_all_reviews():
    user = get_user_by_login(session['login'])
    if not user or not user['is_admin']:
        flash("Доступ запрещён.", "error")
        return redirect("/cabinet")
    
    reviews = fetch_all("""
        SELECT r.*, 
               u.full_name as user_name, 
               u.username,
               t.title as trip_title,
               t.trip_id
        FROM reviews r
        JOIN users u ON r.user_id = u.user_id
        JOIN trips t ON r.trip_id = t.trip_id
        ORDER BY r.created_at DESC
    """)
    
    return render_template("admin_reviews.html", 
                         reviews=reviews, 
                         user=user, 
                         current_tab="reviews")


@app.route("/admin/statistics")
@login_required
def admin_statistics():

    user = get_user_by_login(session['login'])
    if not user or not user['is_admin']:
        flash("Доступ запрещён.", "error")
        return redirect("/cabinet")

    stats = {
        'total_users': fetch_one("SELECT COUNT(*) as count FROM users")['count'],
        'total_trips': fetch_one("SELECT COUNT(*) as count FROM trips")['count'],
        'active_trips': fetch_one("SELECT COUNT(*) as count FROM trips WHERE status = 'active'")['count'],
        'completed_trips': fetch_one("SELECT COUNT(*) as count FROM trips WHERE status = 'completed'")['count'],
        'total_reviews': fetch_one("SELECT COUNT(*) as count FROM reviews")['count'],
        'recent_users': fetch_all("""
            SELECT user_id, full_name, username, is_admin 
            FROM users 
            ORDER BY user_id DESC 
            LIMIT 10
        """),
        'trip_statuses': fetch_all("""
            SELECT status, COUNT(*) as count 
            FROM trips 
            GROUP BY status 
            ORDER BY count DESC
        """)
    }
    
    return render_template("admin_statistics.html", 
                         stats=stats, 
                         user=user, 
                         current_tab="statistics")

@app.route("/admin/clear_applications", methods=["POST"])
@login_required
def admin_clear_applications():
    user = get_user_by_login(session['login'])
    if not user or not user['is_admin']:
        flash("Доступ запрещён.", "error")
        return redirect("/cabinet")
    
    result = execute_query("DELETE FROM participant_applications WHERE status = 'rejected'")
    
    if result:
        flash("Отклонённые заявки очищены.", "success")
    else:
        flash("Ошибка при очистке заявок.", "error")
    
    return redirect("/cabinet?tab=statistics")