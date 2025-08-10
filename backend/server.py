from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from motor.motor_asyncio import AsyncIOMotorClient
import os
from datetime import datetime, timedelta
import uuid
from typing import List, Optional
import asyncio
import httpx
import feedparser
import re
from bs4 import BeautifulSoup
import hashlib

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

app = FastAPI(title="Nepal 60 News API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# MongoDB connection
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27017")
client = AsyncIOMotorClient(MONGO_URL)
db = client.nepal_news

# Pydantic models
class Article(BaseModel):
    id: str
    title: str
    summary_np: Optional[str] = None
    summary_en: Optional[str] = None
    original_content: str
    source: str
    source_url: str
    published_at: datetime
    category: str
    language: str
    image_url: Optional[str] = None
    is_processed: bool = False

class NewsSource(BaseModel):
    id: str
    name: str
    rss_url: str
    language: str
    category: str
    is_active: bool = True
    last_fetched: Optional[datetime] = None

class UserPreference(BaseModel):
    device_id: str
    preferred_language: str = "np"
    categories: List[str] = ["all"]

# Initialize news sources
NEPAL_NEWS_SOURCES = [
    {
        "id": str(uuid.uuid4()),
        "name": "BBC Nepali",
        "rss_url": "http://feeds.bbci.co.uk/nepali/rss.xml",
        "language": "np",
        "category": "general",
        "is_active": True
    },
    {
        "id": str(uuid.uuid4()),
        "name": "Kathmandu Post",
        "rss_url": "https://kathmandupost.com/rss",
        "language": "en",
        "category": "general",
        "is_active": True
    },
    {
        "id": str(uuid.uuid4()),
        "name": "Online Khabar",
        "rss_url": "https://www.onlinekhabar.com/feed",
        "language": "np",
        "category": "general",
        "is_active": True
    },
    {
        "id": str(uuid.uuid4()),
        "name": "Setopati",
        "rss_url": "https://www.setopati.com/feed",
        "language": "np",
        "category": "general",
        "is_active": True
    }
]

# AI Summarization with Gemini
class NewsSummarizer:
    def __init__(self):
        self.google_api_key = "AIzaSyA4gKE7dwwLn1kS3ahwMBndSD_P7JB_k4U"
        
    async def summarize_to_60_words(self, title: str, content: str, target_language: str = "np") -> str:
        """Generate 60-word summary using Gemini"""
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            
            # Clean content
            soup = BeautifulSoup(content, 'html.parser')
            clean_content = soup.get_text()[:2000]  # Limit to 2000 chars
            
            if target_language == "np":
                system_message = """तपाईं एक विशेषज्ञ समाचार सारांशकार हुनुहुन्छ। तपाईंको काम समाचार लेखहरूलाई ठीक ६० शब्दमा सारांश बनाउनु हो। 
                नियमहरू:
                - ठीक ६० शब्द प्रयोग गर्नुहोस्
                - तटस्थ भाषा प्रयोग गर्नुहोस्
                - मुख्य तथ्यहरू मात्र समावेश गर्नुहोस्
                - कुनै व्यक्तिगत राय नदिनुहोस्"""
                
                prompt = f"निम्न समाचारलाई ठीक ६० शब्दमा नेपालीमा सारांश बनाउनुहोस्:\n\nशीर्षक: {title}\n\nसामग्री: {clean_content}"
            else:
                system_message = """You are an expert news summarizer. Your job is to create exactly 60-word summaries of news articles.
                Rules:
                - Use exactly 60 words
                - Use neutral language
                - Include only main facts
                - No personal opinions"""
                
                prompt = f"Summarize the following news article in exactly 60 words in English:\n\nTitle: {title}\n\nContent: {clean_content}"
            
            # Initialize Gemini chat
            chat = LlmChat(
                api_key=self.google_api_key,
                session_id=str(uuid.uuid4()),
                system_message=system_message
            ).with_model("gemini", "gemini-2.5-flash")
            
            user_message = UserMessage(text=prompt)
            response = await chat.send_message(user_message)
            
            summary = response.strip()
            
            # Validate word count
            word_count = len(summary.split())
            if word_count > 65:  # If too long, try to truncate smartly
                words = summary.split()
                summary = " ".join(words[:60])
            
            return summary
            
        except Exception as e:
            print(f"Error in summarization: {e}")
            # Fallback to simple truncation
            words = clean_content.split()
            return " ".join(words[:60]) if len(words) > 60 else clean_content

    async def translate_text(self, text: str, target_language: str) -> str:
        """Translate text between Nepali and English"""
        try:
            from emergentintegrations.llm.chat import LlmChat, UserMessage
            
            if target_language == "np":
                system_message = "You are a professional translator. Translate English text to Nepali accurately while maintaining the meaning and context."
                prompt = f"Translate this English text to Nepali: {text}"
            else:
                system_message = "You are a professional translator. Translate Nepali text to English accurately while maintaining the meaning and context."
                prompt = f"Translate this Nepali text to English: {text}"
            
            chat = LlmChat(
                api_key=self.google_api_key,
                session_id=str(uuid.uuid4()),
                system_message=system_message
            ).with_model("gemini", "gemini-2.5-flash")
            
            user_message = UserMessage(text=prompt)
            response = await chat.send_message(user_message)
            
            return response.strip()
            
        except Exception as e:
            print(f"Error in translation: {e}")
            return text  # Return original text if translation fails

# News ingestion
class NewsIngester:
    def __init__(self):
        self.summarizer = NewsSummarizer()
        
    async def fetch_and_process_news(self):
        """Fetch news from all sources and process them"""
        for source in NEPAL_NEWS_SOURCES:
            try:
                await self.process_source(source)
            except Exception as e:
                print(f"Error processing source {source['name']}: {e}")
    
    async def process_source(self, source: dict):
        """Process a single news source"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(source["rss_url"])
                
                if response.status_code == 200:
                    feed = feedparser.parse(response.content)
                    
                    for entry in feed.entries:
                        # Create unique ID from URL
                        url_hash = hashlib.md5(entry.link.encode()).hexdigest()
                        article_id = f"article_{url_hash}"
                        
                        # Check if article already exists
                        existing = await db.articles.find_one({"id": article_id})
                        if existing:
                            continue
                        
                        # Extract article data
                        title = entry.title
                        content = entry.summary if hasattr(entry, 'summary') else entry.description
                        published = datetime.now()
                        
                        if hasattr(entry, 'published_parsed') and entry.published_parsed:
                            published = datetime(*entry.published_parsed[:6])
                        
                        # Process with AI
                        original_lang = source["language"]
                        
                        if original_lang == "np":
                            summary_np = await self.summarizer.summarize_to_60_words(title, content, "np")
                            summary_en = await self.summarizer.translate_text(summary_np, "en")
                        else:
                            summary_en = await self.summarizer.summarize_to_60_words(title, content, "en")
                            summary_np = await self.summarizer.translate_text(summary_en, "np")
                        
                        # Extract image URL
                        image_url = None
                        if hasattr(entry, 'enclosures') and entry.enclosures:
                            for enclosure in entry.enclosures:
                                if 'image' in enclosure.type:
                                    image_url = enclosure.href
                                    break
                        
                        # Create article document
                        article = {
                            "id": article_id,
                            "title": title,
                            "summary_np": summary_np,
                            "summary_en": summary_en,
                            "original_content": content,
                            "source": source["name"],
                            "source_url": entry.link,
                            "published_at": published,
                            "category": source["category"],
                            "language": original_lang,
                            "image_url": image_url,
                            "is_processed": True
                        }
                        
                        # Save to database
                        await db.articles.insert_one(article)
                        print(f"Added article: {title[:50]}...")
                        
                        # Rate limiting
                        await asyncio.sleep(2)  # 2 seconds between articles
                        
        except Exception as e:
            print(f"Error processing source: {e}")

# Initialize components
news_ingester = NewsIngester()

@app.on_event("startup")
async def startup_event():
    """Initialize database and start background tasks"""
    # Create indexes
    await db.articles.create_index("published_at")
    await db.articles.create_index("category")
    await db.articles.create_index("language")
    
    # Insert news sources if they don't exist
    for source in NEPAL_NEWS_SOURCES:
        existing = await db.sources.find_one({"name": source["name"]})
        if not existing:
            await db.sources.insert_one(source)
    
    # Start background news fetching (commented out for now to avoid rate limits during development)
    # asyncio.create_task(periodic_news_fetch())

async def periodic_news_fetch():
    """Background task to fetch news periodically"""
    while True:
        try:
            await news_ingester.fetch_and_process_news()
            await asyncio.sleep(300)  # Wait 5 minutes between fetches
        except Exception as e:
            print(f"Error in periodic fetch: {e}")
            await asyncio.sleep(60)  # Wait 1 minute on error

# API Endpoints
@app.get("/api/feed")
async def get_news_feed(
    language: str = "np",
    category: str = "general",
    limit: int = 20,
    offset: int = 0
):
    """Get paginated news feed"""
    try:
        query = {"is_processed": True}
        if category != "all":
            query["category"] = category
        
        # Get articles sorted by published date
        cursor = db.articles.find(query).sort("published_at", -1).skip(offset).limit(limit)
        articles = await cursor.to_list(length=limit)
        
        # Format articles for the frontend
        formatted_articles = []
        for article in articles:
            formatted_article = {
                "id": article["id"],
                "title": article["title"],
                "summary": article.get(f"summary_{language}", article.get("summary_np", "")),
                "source": article["source"],
                "published_at": article["published_at"].isoformat(),
                "category": article["category"],
                "image_url": article.get("image_url"),
                "source_url": article["source_url"]
            }
            formatted_articles.append(formatted_article)
        
        return {
            "articles": formatted_articles,
            "has_more": len(formatted_articles) == limit
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/article/{article_id}")
async def get_article_detail(article_id: str, language: str = "np"):
    """Get full article details"""
    try:
        article = await db.articles.find_one({"id": article_id})
        if not article:
            raise HTTPException(status_code=404, detail="Article not found")
        
        return {
            "id": article["id"],
            "title": article["title"],
            "summary": article.get(f"summary_{language}", article.get("summary_np", "")),
            "original_content": article["original_content"],
            "source": article["source"],
            "source_url": article["source_url"],
            "published_at": article["published_at"].isoformat(),
            "category": article["category"],
            "image_url": article.get("image_url")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/fetch-news")
async def manual_news_fetch(background_tasks: BackgroundTasks):
    """Manually trigger news fetch"""
    background_tasks.add_task(news_ingester.fetch_and_process_news)
    return {"message": "News fetch started in background"}

@app.get("/api/categories")
async def get_categories():
    """Get available categories"""
    categories = await db.articles.distinct("category")
    return {"categories": ["all"] + categories}

@app.get("/api/sources")
async def get_sources():
    """Get news sources"""
    sources = await db.sources.find({"is_active": True}).to_list(length=None)
    
    # Convert ObjectId to string for JSON serialization
    formatted_sources = []
    for source in sources:
        if "_id" in source:
            source["_id"] = str(source["_id"])
        formatted_sources.append(source)
    
    return {"sources": formatted_sources}

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)