import configparser


# CONFIG
config = configparser.ConfigParser()
config.read('dwh.cfg')

iam_role = config.get("IAM_ROLE","ARN")

song_data = config.get("S3","SONG_DATA")
log_data = config.get("S3","LOG_DATA")
log_json_path = config.get("S3","LOG_JSONPATH")

# DROP TABLES

staging_events_table_drop = "DROP TABLE IF EXISTS staging_events"
staging_songs_table_drop  = "DROP TABLE IF EXISTS staging_songs"
songplay_table_drop       = "DROP TABLE IF EXISTS songplay"
user_table_drop           = "DROP TABLE IF EXISTS users"
song_table_drop           = "DROP TABLE IF EXISTS song"
artist_table_drop         = "DROP TABLE IF EXISTS artist"
time_table_drop           = "DROP TABLE IF EXISTS time"

# CREATE TABLES

staging_events_table_create=  ("""
CREATE TABLE IF NOT EXISTS staging_events (
    artist          TEXT,
    auth            VARCHAR(25),
    first_name       VARCHAR(45),
    gender          VARCHAR(1), 
    item_in_session   INTEGER,
    last_name        VARCHAR(45),
    length          FLOAT,
    level           VARCHAR(10),
    location        TEXT,
    method          VARCHAR(20),
    page            VARCHAR(25),
    registration    BIGINT,
    session_id       INTEGER,
    song            TEXT,
    status          INTEGER,
    ts              BIGINT,      -- store raw epoch ms
    user_agent       TEXT,
    user_id          VARCHAR
);
""")

staging_songs_table_create = ("""
CREATE TABLE IF NOT EXISTS staging_songs (
    num_songs        INTEGER,
    artist_id        VARCHAR(50),
    artist_latitude  FLOAT,
    artist_longitude FLOAT,
    artist_location  TEXT,
    artist_name      TEXT,
    song_id          VARCHAR(50),
    title            TEXT,
    duration         FLOAT,
    year             INTEGER
);
""")


songplay_table_create = ('''
 CREATE TABLE IF NOT EXISTS songplay(
 songplay_id          INTEGER,
 song_id              VARCHAR(50) distkey,
 artist_id            VARCHAR(50) ,
 user_id              VARCHAR ,
 auth                 VARCHAR(35),
 item_in_session      INTEGER,
 level                VARCHAR(10),
 location             TEXT,
 method               VARCHAR(20),
 page                 VARCHAR(25),
 registration         NUMERIC,
 session_id           INTEGER,
 status               INTEGER,
 ts                   BIGINT,
 user_agent           TEXT
 );
''')

user_table_create = ('''
 CREATE TABLE IF NOT EXISTS users(
 user_id          VARCHAR  sortkey,
 first_name       VARCHAR(45),
 last_name        VARCHAR(45),
 gender           VARCHAR(1),
 level            VARCHAR(10)
 ) diststyle all;
''')

song_table_create = ('''
CREATE TABLE IF NOT EXISTS song(
 song_id         VARCHAR(50)  distkey,
 title           TEXT,
 duration        NUMERIC,
 year            INTEGER,
 artist_id       VARCHAR(50));
''')

artist_table_create = ('''
CREATE TABLE IF NOT EXISTS artist(
 artist_id          VARCHAR(50)  sortkey,
 artist_name        TEXT,
 artist_latitude    NUMERIC,
 artist_longitude   Numeric,
 artist_location    TEXT
 )diststyle all;
''')

time_table_create = ('''
CREATE TABLE IF NOT EXISTS time(
 time_id          BIGINT,
 start_time       TIMESTAMP,
 year             INTEGER,
 quarter          INTEGER,
 month            INTEGER,
 day              INTEGER,
 week             INTEGER,
 is_weekend       BOOLEAN
 );
''')



# STAGING TABLES

staging_events_copy = ("""
COPY staging_events FROM '{}'
    CREDENTIALS 'aws_iam_role={}' 
    REGION 'us-west-2'
    FORMAT AS JSON 'auto';
""").format(log_data, iam_role)

staging_songs_copy = ("""
COPY staging_songs FROM '{}'
    CREDENTIALS 'aws_iam_role={}' 
    REGION 'us-west-2'
    FORMAT AS JSON 'auto';
""").format(song_data, iam_role)


# FINAL TABLES

# FINAL TABLE INSERTS (Corrected for Redshift)

songplay_table_insert = ("""
INSERT INTO songplay(songplay_id, song_id, artist_id, user_id, auth, item_in_session, level, location, method, page, registration, session_id, status, ts, user_agent)
SELECT 
    row_number() OVER (ORDER BY se.ts) AS songplay_id,
    ss.song_id AS song_id,
    ss.artist_id AS artist_id,
    se.user_id AS user_id,
    se.auth AS auth,
    se.item_in_session AS item_in_session,
    se.level AS level,
    se.location AS location,
    se.method AS method,
    se.page AS page,
    se.registration AS registration,
    se.session_id AS session_id,
    se.status AS status,
    se.ts AS ts,
    se.user_agent AS user_agent
FROM staging_events AS se
JOIN staging_songs AS ss 
    ON se.artist = ss.artist_name 
   AND se.song = ss.title
WHERE se.ts IS NOT NULL AND se.ts > 0
  AND se.page = 'NextSong';
""")

user_table_insert = ("""
INSERT INTO users(user_id, first_name, last_name, gender, level)
SELECT DISTINCT user_id, first_name, last_name, gender, level
FROM staging_events
WHERE user_id IS NOT NULL;
""")

song_table_insert = ("""
INSERT INTO song(song_id, title, duration, year, artist_id)
SELECT DISTINCT song_id, title, duration, year, artist_id
FROM staging_songs
WHERE song_id IS NOT NULL;
""")

artist_table_insert = ("""
INSERT INTO artist(artist_id, artist_name, artist_latitude, artist_longitude, artist_location)
SELECT DISTINCT artist_id, artist_name, artist_latitude, artist_longitude, artist_location
FROM staging_songs
WHERE artist_id IS NOT NULL;
""")

time_table_insert = ("""
INSERT INTO time (time_id, start_time, year, quarter, month, day, week, is_weekend)
SELECT DISTINCT 
       ts AS time_id,
       TIMESTAMP 'epoch' + ts/1000 * interval '1 second' AS start_time,
       EXTRACT(year FROM TIMESTAMP 'epoch' + ts/1000 * interval '1 second') AS year,
       EXTRACT(quarter FROM TIMESTAMP 'epoch' + ts/1000 * interval '1 second') AS quarter,
       EXTRACT(month FROM TIMESTAMP 'epoch' + ts/1000 * interval '1 second') AS month,
       EXTRACT(day FROM TIMESTAMP 'epoch' + ts/1000 * interval '1 second') AS day,
       EXTRACT(week FROM TIMESTAMP 'epoch' + ts/1000 * interval '1 second') AS week,
       CASE 
           WHEN EXTRACT(dow FROM TIMESTAMP 'epoch' + ts/1000 * interval '1 second') IN (6,0) 
           THEN true ELSE false 
       END AS is_weekend
FROM staging_events
WHERE ts IS NOT NULL
  AND ts > 0
  AND page = 'NextSong';
""")


# QUERY LISTS

create_table_queries = [staging_events_table_create, staging_songs_table_create, songplay_table_create, user_table_create, song_table_create, artist_table_create, time_table_create]
drop_table_queries = [staging_events_table_drop, staging_songs_table_drop, songplay_table_drop, user_table_drop, song_table_drop, artist_table_drop, time_table_drop]
copy_table_queries = [staging_events_copy, staging_songs_copy]
insert_table_queries = [songplay_table_insert, user_table_insert, song_table_insert, artist_table_insert, time_table_insert]