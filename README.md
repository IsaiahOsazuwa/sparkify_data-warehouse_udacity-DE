
  # Sparkify Data Warehouse Project

## Project Overview
The objective of this project is to develop a data warehouse for **Sparkify**, a music streaming startup. This data warehouse will empower Sparkify to analyze user activity, song plays, and artist popularity. By transforming raw JSON log and song data into a structured star schema, the analytics team can address questions such as:

-   Which songs and artists are the most popular?
    
-   Who are the most active users?
    
-   What are the peak hours for song plays?
    

The data warehouse is built on **Amazon Redshift**, which facilitates rapid querying and analysis of large datasets.

---

## Database Schema Design

The database employs a **star schema** design:

### Fact Table
- **songplay**: Stores song play events.  
  Key columns: `songplay_id` (PK), `user_id`, `song_id`, `artist_id`, `start_time`, `level`, `session_id`, `location`, `user_agent`.

### Dimension Tables
- **users**: Stores user information.  
  Columns: `user_id` (PK), `first_name`, `last_name`, `gender`, `level`.

- **songs**: Stores song metadata.  
  Columns: `song_id` (PK), `title`, `artist_id`, `year`, `duration`.

- **artists**: Stores artist metadata.  
  Columns: `artist_id` (PK), `artist_name`, `artist_location`, `artist_latitude`, `artist_longitude`.

- **time**: Stores timestamps broken down for analysis.  
  Columns: `time_id` (PK), `start_time`, `hour`, `day`, `week`, `month`, `quarter`, `year`, `is_weekend`.

**Justification:**  
The star schema design allows for efficient analytical queries with minimal joins. The **songplay fact table** references all dimension tables, enabling insights into user behavior, song popularity, and time-based trends.


---

## ETL Pipeline

The ETL pipeline consist of the following steps:

1. **Extract**: Load raw JSON log data (user activity) and song data from Amazon S3 into staging tables.  
2. **Transform**: Convert timestamps from epoch milliseconds to `TIMESTAMP` and clean/filter records.  
3. **Load**: Insert transformed data into the fact and dimension tables, ensuring uniqueness and integrity.  

This pipeline guarantees that analytics-ready data is accessible for business intelligence queries, dashboards, or reporting.

---

## Example Queries

Here are some example queries that demonstrate potential insights:

```sql
-- Most played song
SELECT s.title, COUNT(sp.songplay_id) AS play_count
FROM songplay sp
JOIN song s ON sp.song_id = s.song_id
GROUP BY s.title
ORDER BY play_count DESC
LIMIT 5;

-- Highest usage hour
SELECT EXTRACT(hour FROM t.start_time) AS hour, COUNT(sp.songplay_id) AS plays
FROM songplay sp
JOIN time t ON sp.ts = t.time_id
GROUP BY hour
ORDER BY plays DESC
LIMIT 1;

-- Most active users
SELECT u.user_id, u.first_name, u.last_name, COUNT(sp.songplay_id) AS total_plays
FROM songplay sp
JOIN users u ON sp.user_id = u.user_id
GROUP BY u.user_id, u.first_name, u.last_name
ORDER BY total_plays DESC
LIMIT 5;
