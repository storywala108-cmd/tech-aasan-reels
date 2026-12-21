# Tech आसान: daily AI-tool reels

Makes one Gen-Z Hinglish reel a day about a free AI tool and posts it to Instagram + Facebook. Runs on GitHub Actions, the laptop can be off.

- `autoreel.py`: topic (GitHub, or the owner's sheet) -> facts from the official page -> script -> voice -> video -> checks -> stock -> post
- `engine/flow.py`: same speaking speed, short pauses and same level in every line; a reel that fails is not posted
- `engine/scenes.py`: 9 scene types, 4 looks in rotation
- `tests/test_rules.py`: language, fact and once-a-day rules

Secrets: `GEMINI_API_KEY`, `FB_PAGE_ID`, `FB_PAGE_TOKEN`, `IG_USER_ID`
Variables: `AUTO_MAKE` (on/off), `AUTO_POST` (on/off, default off), `POST_TIME` (IST slots, 13:00,19:00 = 2 reels a day), `STOCK_TARGET` (5), `VOICE` (Puck), `TOPIC_SHEET_CSV` (optional)

## YouTube (Tech आसान channel on rk2082)
- youtube.py: upload long videos (YT_UPLOAD=on, privacy YT_PRIVACY default private) and reply to new comments with the tool link every 30 min (YT_REPLY=on). Both OFF by default.
- Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (Google Cloud project 'Tech Aasan YouTube', OAuth app 'Tech Aasan Uploader', in production, unverified). YouTube has no DMs and the API cannot pin comments: link is the first description line + reply.
- Videos stay private until Google's API audit approves the project (form: YouTube API Services audit).

