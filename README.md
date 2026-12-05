# 🎂 Immich Birthdays for Home Assistant

A lightweight Home Assistant custom integration that retrieves birthdays and face avatars from your self-hosted [Immich](https://immich.app/) photo library.

---

## ✨ Features

- **Automated Sync**: Automatically syncs recognized people with `birthDate` set in Immich.
- **Face Avatars**: Exposes each person's cropped face thumbnail as `entity_picture` (via an authenticated local proxy view), without exposing your Immich API key to browser clients.
- **Dynamic Rank Sensors** (`sensor.upcoming_birthday_1` to `sensor.upcoming_birthday_10`):
  - Chronological slots that automatically represent whoever has the 1st, 2nd, 3rd... upcoming birthday.
  - Dynamically updates name, avatar, age, countdown, and same-day metadata (`is_next`, `same_day_count`) — **no need to explicitly list or hardcode individual people** in your dashboards!
- **Aggregate Sensors** (`sensor.next_birthdays`, `sensor.next_birthday_count`):
  - `sensor.next_birthdays`: Summarizes everyone sharing the next upcoming birthday (including same-day ties!) and exposes full lists in attributes.
  - `sensor.next_birthday_count`: Reports how many people share the next upcoming birthday date (e.g. `2` when two people share a birthday), making conditional multi-hero dashboard layouts effortless.
- **Dedicated Sensor per Person**:
  - Individual sensors for each person (`sensor.<name>_birthday`) if you prefer pinning specific individuals.
- **Calendar Entity** (`calendar.birthdays`):
  - Full-day annual recurring events with turning age in the summary (combines same-day ties in the active state).
- **Daily Push Notifications** (optional):
  - Automatically notifies all installed Home Assistant Companion Apps (all users/devices) at a configurable time of day when someone has a birthday.
  - Sends one notification per birthday person with their cropped Immich face photo attached.
  - Localized in English and German based on your Home Assistant language setting, with an `immich_birthdays.send_test_notification` action for easy testing.
- **Bubble Card Friendly**: Designed specifically to look stunning on [Bubble Card](https://github.com/Clooos/Bubble-Card) buttons with conditional highlights for birthdays happening today!

---

## 🚀 Installation

### Option 1: Via HACS (Custom Repository)

1. In Home Assistant, open **HACS** → **Integrations**.
2. Click the top-right menu (⋮) → **Custom repositories**.
3. Add your repository URL:
   - Category: **Integration**
4. Click **Download**, then restart Home Assistant.

### Option 2: Manual Installation

1. Copy the `custom_components/immich_birthdays/` directory into your Home Assistant `<config>/custom_components/` folder:
   ```
   config/
   └── custom_components/
       └── immich_birthdays/
           ├── __init__.py
           ├── calendar.py
           ├── config_flow.py
           ├── const.py
           ├── coordinator.py
           ├── manifest.json
           ├── notifications.py
           ├── sensor.py
           ├── services.yaml
           ├── strings.json
           ├── view.py
           └── translations/
   ```
2. Restart Home Assistant.

---

## ⚙️ Configuration

1. In Home Assistant, navigate to **Settings** → **Devices & Services** → **Add Integration**.
2. Search for **Immich Birthdays**.
3. Fill in your connection details:
   - **Immich Server URL**: e.g., `https://your-immich.example.com` or `http://192.168.1.100:2283`
   - **API Key**: Generated in Immich (*Account Settings → API Keys*)
4. Click **Submit**. All people with birthdays will automatically populate as entities!

### 🔧 Options & Reconfigure
You can update your Immich server URL, API key, SSL settings, and daily notification preferences at any time:
- Click **Configure** on the integration card to adjust your connection or notification options (enable/disable daily notifications and set the time of day).
- Or use Home Assistant's native **Reconfigure** flow if your server URL changes or connection fails.

### 🔔 Daily Birthday Notifications
When **Enable daily birthday notifications** is turned on in the integration options:
- At the configured **Notification time** each day, every installed Home Assistant Companion App (`notify.mobile_app_*`) receives a push notification for each person whose birthday is today, including their face thumbnail from Immich.
- If multiple people share a birthday, each person gets their own notification with their photo.
- Notification text automatically uses **German** or **English** matching your Home Assistant language setting.
- You can test notifications anytime via **Developer Tools → Actions** → `immich_birthdays.send_test_notification`.
- *Note:* Your phone must be able to reach your Home Assistant instance when the notification arrives (local network, VPN, Nabu Casa, or external URL) to display the attached photo.

---

## 🎴 Bubble Card Examples

### Next Upcoming Birthday Button (Dynamic Rank 1)

Display whoever has the next upcoming birthday dynamically. When it's their birthday today, the card pulses with a celebratory golden border:

```yaml
type: custom:bubble-card
card_type: button
entity: sensor.upcoming_birthday_1
button_type: state
show_state: true
show_name: true
show_attribute: false
styles: |
  ${state === 'Today' ? `
    .bubble-button-card {
      background: rgba(255, 193, 7, 0.2) !important;
      border: 2px solid #ffc107 !important;
      animation: pulse 2s infinite;
    }
    .bubble-icon {
      color: #ffc107 !important;
    }
  ` : ''}
```

### Highlighting Multiple Same-Day Birthdays

When two or more people share the next birthday date, you can conditionally promote `sensor.upcoming_birthday_2` (and `_3`) to match your featured hero card using native Home Assistant `visibility` conditions with `sensor.next_birthday_count`:

```yaml
# Featured hero card for a tied 2nd birthday
type: custom:bubble-card
card_type: button
entity: sensor.upcoming_birthday_2
button_type: state
show_state: true
show_name: true
visibility:
  - condition: numeric_state
    entity: sensor.next_birthday_count
    above: 1
```

In your grid below, hide `sensor.upcoming_birthday_2` when `above: 1` (using `below: 2`) and conditionally reveal `sensor.upcoming_birthday_6` when `above: 1` to keep a balanced 2×2 layout.

### Horizontal Stack of Next Upcoming Birthdays

With dynamic rank sensors, you never have to hardcode entity names or reconfigure dashboard cards when birthdays pass:

```yaml
type: horizontal-stack
cards:
  - type: custom:bubble-card
    card_type: button
    entity: sensor.upcoming_birthday_1
    button_type: state
    show_state: true
    show_name: true
  - type: custom:bubble-card
    card_type: button
    entity: sensor.upcoming_birthday_2
    button_type: state
    show_state: true
    show_name: true
  - type: custom:bubble-card
    card_type: button
    entity: sensor.upcoming_birthday_3
    button_type: state
    show_state: true
    show_name: true
```

### Dynamic List with Auto-Entities (Optional)

If you use `auto-entities`, you can automatically list all individual birthdays sorted chronologically:

```yaml
type: custom:auto-entities
card:
  type: entities
  title: 🎂 All Upcoming Birthdays
filter:
  include:
    - entity_id: "sensor.*_birthday"
  exclude:
    - entity_id: "sensor.upcoming_birthday_*"
sort:
  method: attribute
  attribute: days_until
  numeric: true
```
