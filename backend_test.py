#!/usr/bin/env python3
"""
Comprehensive Backend Testing for Nepal 60 News Application
Tests all API endpoints, AI integration, and database operations
"""

import asyncio
import httpx
import json
import time
from datetime import datetime
import os
import sys

# Add backend to path for imports
sys.path.append('/app/backend')

# Test configuration
BACKEND_URL = "https://5d3e4c40-ac36-480f-8177-8b53522cd03f.preview.emergentagent.com/api"
TIMEOUT = 30.0

class BackendTester:
    def __init__(self):
        self.client = None
        self.test_results = {
            "health_check": False,
            "database_connection": False,
            "api_endpoints": {},
            "news_ingestion": False,
            "ai_summarization": False,
            "categories": False,
            "sources": False,
            "feed_retrieval": False,
            "article_detail": False
        }
        self.errors = []
        
    async def setup(self):
        """Setup test client"""
        self.client = httpx.AsyncClient(timeout=TIMEOUT)
        
    async def cleanup(self):
        """Cleanup test client"""
        if self.client:
            await self.client.aclose()
    
    async def test_health_check(self):
        """Test health check endpoint"""
        print("🔍 Testing health check endpoint...")
        try:
            response = await self.client.get(f"{BACKEND_URL}/health")
            if response.status_code == 200:
                data = response.json()
                if "status" in data and data["status"] == "healthy":
                    self.test_results["health_check"] = True
                    print("✅ Health check passed")
                    return True
                else:
                    self.errors.append("Health check returned invalid response format")
            else:
                self.errors.append(f"Health check failed with status {response.status_code}")
        except Exception as e:
            self.errors.append(f"Health check error: {str(e)}")
        
        print("❌ Health check failed")
        return False
    
    async def test_categories_endpoint(self):
        """Test categories endpoint"""
        print("🔍 Testing categories endpoint...")
        try:
            response = await self.client.get(f"{BACKEND_URL}/categories")
            if response.status_code == 200:
                data = response.json()
                if "categories" in data and isinstance(data["categories"], list):
                    self.test_results["categories"] = True
                    print(f"✅ Categories endpoint working - found {len(data['categories'])} categories")
                    return True
                else:
                    self.errors.append("Categories endpoint returned invalid format")
            else:
                self.errors.append(f"Categories endpoint failed with status {response.status_code}")
        except Exception as e:
            self.errors.append(f"Categories endpoint error: {str(e)}")
        
        print("❌ Categories endpoint failed")
        return False
    
    async def test_sources_endpoint(self):
        """Test sources endpoint"""
        print("🔍 Testing sources endpoint...")
        try:
            response = await self.client.get(f"{BACKEND_URL}/sources")
            if response.status_code == 200:
                data = response.json()
                if "sources" in data and isinstance(data["sources"], list):
                    sources = data["sources"]
                    expected_sources = ["BBC Nepali", "Kathmandu Post", "Online Khabar", "Setopati"]
                    found_sources = [s.get("name", "") for s in sources]
                    
                    if any(expected in found_sources for expected in expected_sources):
                        self.test_results["sources"] = True
                        print(f"✅ Sources endpoint working - found {len(sources)} sources")
                        print(f"   Sources: {', '.join(found_sources)}")
                        return True
                    else:
                        self.errors.append(f"Expected Nepali news sources not found. Found: {found_sources}")
                else:
                    self.errors.append("Sources endpoint returned invalid format")
            else:
                self.errors.append(f"Sources endpoint failed with status {response.status_code}")
        except Exception as e:
            self.errors.append(f"Sources endpoint error: {str(e)}")
        
        print("❌ Sources endpoint failed")
        return False
    
    async def test_news_ingestion(self):
        """Test manual news fetch endpoint"""
        print("🔍 Testing news ingestion (fetch-news endpoint)...")
        try:
            response = await self.client.post(f"{BACKEND_URL}/fetch-news")
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "background" in data["message"].lower():
                    self.test_results["news_ingestion"] = True
                    print("✅ News ingestion endpoint working - fetch started in background")
                    
                    # Wait a bit for background processing
                    print("   Waiting 10 seconds for background processing...")
                    await asyncio.sleep(10)
                    return True
                else:
                    self.errors.append("News fetch endpoint returned unexpected response")
            else:
                self.errors.append(f"News fetch endpoint failed with status {response.status_code}")
        except Exception as e:
            self.errors.append(f"News ingestion error: {str(e)}")
        
        print("❌ News ingestion failed")
        return False
    
    async def test_feed_endpoint(self):
        """Test news feed endpoint"""
        print("🔍 Testing news feed endpoint...")
        try:
            # Test with different parameters
            test_params = [
                {"language": "np", "limit": 5},
                {"language": "en", "limit": 5},
                {"category": "general", "limit": 3}
            ]
            
            for params in test_params:
                response = await self.client.get(f"{BACKEND_URL}/feed", params=params)
                if response.status_code == 200:
                    data = response.json()
                    if "articles" in data and isinstance(data["articles"], list):
                        articles = data["articles"]
                        print(f"✅ Feed endpoint working - returned {len(articles)} articles for params {params}")
                        
                        # Check article structure
                        if articles:
                            article = articles[0]
                            required_fields = ["id", "title", "summary", "source", "published_at"]
                            if all(field in article for field in required_fields):
                                self.test_results["feed_retrieval"] = True
                                print("   Article structure is valid")
                                
                                # Test AI summarization by checking summary content
                                if article.get("summary") and len(article["summary"].split()) > 0:
                                    word_count = len(article["summary"].split())
                                    print(f"   Summary word count: {word_count} words")
                                    if 30 <= word_count <= 80:  # Allow some flexibility around 60 words
                                        self.test_results["ai_summarization"] = True
                                        print("✅ AI summarization appears to be working (reasonable word count)")
                                    else:
                                        print(f"⚠️  Summary word count ({word_count}) not close to 60 words target")
                                
                                return True
                            else:
                                self.errors.append(f"Article missing required fields: {required_fields}")
                        else:
                            print("   No articles returned (may be expected if no news has been processed yet)")
                            self.test_results["feed_retrieval"] = True  # Endpoint works, just no data
                            return True
                    else:
                        self.errors.append("Feed endpoint returned invalid format")
                else:
                    self.errors.append(f"Feed endpoint failed with status {response.status_code}: {response.text}")
        except Exception as e:
            self.errors.append(f"Feed endpoint error: {str(e)}")
        
        print("❌ Feed endpoint failed")
        return False
    
    async def test_article_detail_endpoint(self):
        """Test article detail endpoint"""
        print("🔍 Testing article detail endpoint...")
        try:
            # First get some articles from feed
            response = await self.client.get(f"{BACKEND_URL}/feed", params={"limit": 1})
            if response.status_code == 200:
                data = response.json()
                articles = data.get("articles", [])
                
                if articles:
                    article_id = articles[0]["id"]
                    
                    # Test article detail endpoint
                    detail_response = await self.client.get(f"{BACKEND_URL}/article/{article_id}")
                    if detail_response.status_code == 200:
                        detail_data = detail_response.json()
                        required_fields = ["id", "title", "summary", "original_content", "source"]
                        
                        if all(field in detail_data for field in required_fields):
                            self.test_results["article_detail"] = True
                            print("✅ Article detail endpoint working")
                            return True
                        else:
                            self.errors.append("Article detail missing required fields")
                    else:
                        self.errors.append(f"Article detail failed with status {detail_response.status_code}")
                else:
                    print("   No articles available to test detail endpoint")
                    # This is not necessarily a failure - just no data yet
                    return True
            else:
                self.errors.append("Could not get articles to test detail endpoint")
        except Exception as e:
            self.errors.append(f"Article detail endpoint error: {str(e)}")
        
        print("❌ Article detail endpoint failed")
        return False
    
    async def test_database_operations(self):
        """Test database connectivity through API responses"""
        print("🔍 Testing database operations...")
        try:
            # Test if we can get sources (requires DB)
            sources_response = await self.client.get(f"{BACKEND_URL}/sources")
            categories_response = await self.client.get(f"{BACKEND_URL}/categories")
            
            if sources_response.status_code == 200 and categories_response.status_code == 200:
                self.test_results["database_connection"] = True
                print("✅ Database operations working (sources and categories accessible)")
                return True
            else:
                self.errors.append("Database operations failed - could not access sources or categories")
        except Exception as e:
            self.errors.append(f"Database operations error: {str(e)}")
        
        print("❌ Database operations failed")
        return False
    
    async def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Nepal 60 News Backend Tests")
        print(f"   Backend URL: {BACKEND_URL}")
        print("=" * 60)
        
        await self.setup()
        
        try:
            # Test in logical order
            await self.test_health_check()
            await self.test_database_operations()
            await self.test_sources_endpoint()
            await self.test_categories_endpoint()
            await self.test_news_ingestion()
            
            # Wait a bit more for news processing
            print("   Waiting additional 15 seconds for news processing...")
            await asyncio.sleep(15)
            
            await self.test_feed_endpoint()
            await self.test_article_detail_endpoint()
            
        finally:
            await self.cleanup()
        
        # Print results
        self.print_results()
    
    def print_results(self):
        """Print test results summary"""
        print("\n" + "=" * 60)
        print("🏁 TEST RESULTS SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result)
        
        print(f"Overall: {passed_tests}/{total_tests} tests passed")
        print()
        
        for test_name, result in self.test_results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{status} {test_name.replace('_', ' ').title()}")
        
        if self.errors:
            print("\n🚨 ERRORS ENCOUNTERED:")
            for i, error in enumerate(self.errors, 1):
                print(f"{i}. {error}")
        
        print("\n" + "=" * 60)
        
        # Determine critical issues
        critical_failures = []
        if not self.test_results["health_check"]:
            critical_failures.append("Health check failed - backend may not be running")
        if not self.test_results["database_connection"]:
            critical_failures.append("Database connection failed")
        if not self.test_results["news_ingestion"]:
            critical_failures.append("News ingestion pipeline not working")
        
        if critical_failures:
            print("🚨 CRITICAL ISSUES:")
            for issue in critical_failures:
                print(f"   - {issue}")
        else:
            print("✅ No critical issues detected")
        
        return passed_tests, total_tests, critical_failures

async def main():
    """Main test runner"""
    tester = BackendTester()
    await tester.run_all_tests()
    return tester

if __name__ == "__main__":
    asyncio.run(main())