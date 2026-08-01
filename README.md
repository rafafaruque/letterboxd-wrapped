# Letterboxd Wrapped 🎬

An animated "Spotify Wrapped"-style web app that generates a personalized summary of your movie-watching year. Just enter your Letterboxd username and watch your stats come to life.

**See your:** total films watched, hours spent, top genres/directors/actors, highest/lowest rated films, decade breakdown, and personalized recommendations.

## Tech Stack

- **Backend:** Python (Flask API, Playwright scraper, TMDB integration)
- **Frontend:** React, Vite, Framer Motion animations
- **Architecture:** Full-stack with REST API, real-time data generation

## Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+
- TMDB API key (free at https://www.themoviedb.org/settings/api)

### Setup

1. **Clone & install dependencies**
```bash
git clone https://github.com/YOUR_USERNAME/letterboxd-wrapped.git
cd letterboxd-wrapped

# Backend dependencies
pip install -r requirements.txt

# Frontend dependencies
npm install
```

2. **Add your TMDB API key**
```bash
cp .env.example .env
# Edit .env and paste your TMDB v3 API key
```

3. **Start both servers**

**Terminal 1 — Backend (Flask on port 5000):**
```bash
python3 app.py
```

**Terminal 2 — Frontend (Vite on port 3000):**
```bash
npm run dev
```

4. **Open http://localhost:3000 and generate your wrapped!**

## Features

✨ **10-screen animated experience:**
- Intro splash screen
- Overall stats (films, hours, ratings)
- Top genres, directors, and actors
- Highest & lowest rated films
- Decade breakdown chart
- Personalized recommendations
- Credits screen

🚀 **Performance optimized:**
- Playwright for Cloudflare bypass
- Intelligent film matching (year-aware)
- ~2 mins for 185+ film diaries

🔑 **Shareable setup:**
- One TMDB key shared across users
- Others just enter their username
- No API key sharing needed

## How It Works

1. **Scraping:** Playwright scrapes your public Letterboxd diary
2. **Enrichment:** TMDB API provides cast, director, genres, posters, recommendations
3. **Processing:** Stats aggregation, film matching, recommendation ranking
4. **Display:** React frontend with Framer Motion animations

## Notes

- Your Letterboxd profile must be **public**
- TMDB API is free and instant to set up
- Request delays are intentionally respectful to servers
- Letterboxd ToS technically prohibits scraping (but this is how most Letterboxd projects work)

## Build for Production

```bash
npm run build
# Output goes to dist/
```
