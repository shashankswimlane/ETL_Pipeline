CREATE EXTERNAL TABLE IF NOT EXISTS top_videos (
  video_id string,
  trending_date string,
  title string,
  views bigint,
  likes bigint,
  dislikes bigint,
  comment_count bigint,
  thumbnail_link string,
  comments_disabled string,
  ratings_disabled string,
  video_error_or_removed string,
  description string,
  country string,
  processed_at timestamp
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES (
  'ignore.malformed.json' = 'true'
)
STORED AS TEXTFILE
LOCATION 's3://my-bucket-etl/processed/youtube/'
TBLPROPERTIES (
  'classification' = 'json'
);
