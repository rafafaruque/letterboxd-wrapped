# Letterboxd Wrapped — Resume Summary

## Project Overview
Built a full-stack web application that generates an animated "Spotify Wrapped"-style summary of a user's movie-watching year by scraping Letterboxd data and enriching it with TMDB metadata.

## Tech Stack
**Backend:** Python (Playwright, BeautifulSoup, Flask, TMDB API)  
**Frontend:** React, Vite, Framer Motion  
**Architecture:** Headless browser automation + REST API + animated SPA

## Key Features & Accomplishments

- **Web Scraping & Automation**
  - Implemented Playwright-based web scraper to bypass Cloudflare bot protection on Letterboxd
  - Fixed HTML selector mismatches and adapted to dynamic page structure changes
  - Added stealth mode and browser fingerprint masking for reliable scraping

- **Data Enrichment & Processing**
  - Integrated TMDB API for film metadata (cast, director, genres, runtime, posters, recommendations)
  - Implemented intelligent film matching (year-aware, popularity ranking) to reduce false matches
  - Built recommendation engine that ranks unwatched films by overlap with highly-rated seed films

- **Backend Optimization**
  - Converted CLI tool into Flask REST API with CORS support
  - Reduced request delays from 1.0s to 0.3s per request (3x speedup)
  - Implemented environment-based configuration (.env) for API key management
  - Built on-demand wrapped generation (185+ films processed in ~2 minutes)

- **Frontend & Animation**
  - Created 10-screen animated reveal experience using Framer Motion
  - Responsive design with smooth page transitions and staggered animations
  - Displays stats (films watched, hours, ratings, top genres/directors/actors, decade breakdown)
  - Shows user's highest/lowest rated films + personalized recommendations

- **Problem Solving**
  - Fixed Cloudflare anti-bot detection by implementing headless browser with stealth techniques
  - Handled Python 3.9 compatibility (type hints, Optional vs union syntax)
  - Debugged HTML selector changes and adapted scraper to new page structures
  - Addressed image loading issues with improved film matching accuracy

## Skills Demonstrated
Full-stack development, web scraping, API integration, Python async/concurrency, React component architecture, CSS animations, REST API design, debugging, performance optimization
