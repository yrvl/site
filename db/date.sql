INSERT INTO vacation_types (type_name) VALUES 
('Активный отдых'),
('Пляжный отдых'),
('Горнолыжный спорт'),
('Экскурсии'),
('Кемпинг'),
('Гастрономический туризм'),
('Экотуризм'),
('Спортивный туризм'),
('Исторический туризм'),
('Культурный туризм')
ON CONFLICT (type_name) DO NOTHING;

INSERT INTO cities (city_name) VALUES 
('Москва'),
('Санкт-Петербург'),
('Казань'),
('Сочи'),
('Екатеринбург'),
('Новосибирск'),
('Калининград'),
('Владивосток'),
('Краснодар'),
('Ростов-на-Дону'),
('Нижний Новгород'),
('Самара'),
('Омск'),
('Челябинск'),
('Уфа'),
('Красноярск'),
('Воронеж'),
('Пермь'),
('Волгоград')
ON CONFLICT (city_name) DO NOTHING;

INSERT INTO users (
    full_name,
    username,
    city,
    password_hash,
    contact_info,
    is_admin
) VALUES (
    'Администратор Системы',
    'admin1',
    'Москва',
    '123456',
    'admin@travel.com',
    TRUE
)
ON CONFLICT (username) DO NOTHING;
