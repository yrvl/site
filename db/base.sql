DROP TABLE IF EXISTS user_interests CASCADE;
DROP TABLE IF EXISTS reviews CASCADE;
DROP TABLE IF EXISTS cities CASCADE;
DROP TABLE IF EXISTS route_points CASCADE;
DROP TABLE IF EXISTS trip_participants CASCADE;
DROP TABLE IF EXISTS trips CASCADE;
DROP TABLE IF EXISTS participant_applications CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS vacation_types CASCADE;

CREATE TABLE users (
    user_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(255) NOT NULL,
    username VARCHAR(255) UNIQUE NOT NULL,
    city VARCHAR(255) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    birth_date DATE,
    contact_info TEXT,
    is_admin BOOLEAN DEFAULT FALSE
);

CREATE TABLE vacation_types (
    type_name VARCHAR(255) PRIMARY KEY
);

CREATE TABLE user_interests (
    user_id INTEGER NOT NULL,
    type_name VARCHAR(255) NOT NULL,
    PRIMARY KEY (user_id, type_name),
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,
    FOREIGN KEY (type_name)
        REFERENCES vacation_types(type_name)
        ON DELETE CASCADE
);

CREATE TABLE trips (
    trip_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    seats_count INTEGER NOT NULL CHECK (seats_count > 0),
    companion_requirements TEXT,
    status VARCHAR(50)
        CHECK (status IN ('planned', 'active', 'completed', 'cancelled'))
        DEFAULT 'planned',
    start_date DATE NOT NULL,
    end_date DATE,
    organizer_id INTEGER NOT NULL,
    FOREIGN KEY (organizer_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
);

CREATE TABLE cities (
    city_name VARCHAR(255) PRIMARY KEY
);

CREATE TABLE route_points (
    point_number INTEGER NOT NULL,
    trip_id INTEGER NOT NULL,
    city_name VARCHAR(255) NOT NULL,
    
    PRIMARY KEY (point_number, trip_id),
    
    CONSTRAINT fk_route_point_trip 
        FOREIGN KEY (trip_id) 
        REFERENCES trips(trip_id)
        ON DELETE CASCADE,
    
    CONSTRAINT fk_route_point_city 
        FOREIGN KEY (city_name) 
        REFERENCES cities(city_name)
        ON DELETE RESTRICT
);

CREATE TABLE trip_participants (
    trip_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    PRIMARY KEY (trip_id, user_id),
    FOREIGN KEY (trip_id)
        REFERENCES trips(trip_id)
        ON DELETE CASCADE,
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
);

CREATE TABLE participant_applications (
    application_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trip_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    status VARCHAR(50) DEFAULT 'pending',
    message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_application UNIQUE (trip_id, user_id),
    FOREIGN KEY (trip_id)
        REFERENCES trips(trip_id)
        ON DELETE CASCADE,
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
);

CREATE TABLE reviews (
    review_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    trip_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    text TEXT,
    rating INTEGER CHECK (rating BETWEEN 1 AND 5),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (trip_id)
        REFERENCES trips(trip_id)
        ON DELETE CASCADE,
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
);