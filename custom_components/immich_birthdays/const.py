"""Constants for Immich Birthdays integration."""

DOMAIN = "immich_birthdays"

CONF_HOST = "host"
CONF_API_KEY = "api_key"
CONF_SSL_VERIFY = "ssl_verify"
CONF_NOTIFY_ENABLED = "notify_enabled"
CONF_NOTIFY_TIME = "notify_time"

DEFAULT_NAME = "Immich Birthdays"
DEFAULT_SCAN_INTERVAL = 3600  # Poll every 1 hour
DEFAULT_NOTIFY_ENABLED = False
DEFAULT_NOTIFY_TIME = "09:00:00"

SERVICE_SEND_TEST_NOTIFICATION = "send_test_notification"

ATTR_DAYS_UNTIL = "days_until"
ATTR_AGE = "age"
ATTR_NEXT_AGE = "next_age"
ATTR_BIRTH_DATE = "birth_date"
ATTR_NEXT_BIRTHDAY = "next_birthday"
ATTR_IS_TODAY = "is_today"
ATTR_IS_NEXT = "is_next"
ATTR_SAME_DAY_COUNT = "same_day_count"
ATTR_PERSON_ID = "person_id"
ATTR_IS_FAVORITE = "is_favorite"
ATTR_UPCOMING_BIRTHDAYS = "upcoming_birthdays"
ATTR_TODAY_BIRTHDAYS = "today_birthdays"
