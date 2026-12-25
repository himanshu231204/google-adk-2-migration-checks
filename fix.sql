UPDATE events
SET timestamp =
  datetime(CAST(json_extract(event_data, '$.timestamp') AS INTEGER), 'unixepoch')
  || substr(printf('%.6f', json_extract(event_data, '$.timestamp')), -7);
