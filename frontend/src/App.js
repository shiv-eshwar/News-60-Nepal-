import React, { useState, useEffect, useCallback } from 'react';
import './App.css';

function App() {
  const [articles, setArticles] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [language, setLanguage] = useState('np');
  const [category, setCategory] = useState('general');
  const [loading, setLoading] = useState(true);
  const [isSwipeAnimating, setIsSwipeAnimating] = useState(false);
  const [swipeDirection, setSwipeDirection] = useState('');

  const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

  // Fetch news articles
  const fetchNews = useCallback(async () => {
    try {
      setLoading(true);
      const response = await fetch(
        `${BACKEND_URL}/api/feed?language=${language}&category=${category}&limit=50`
      );
      const data = await response.json();
      setArticles(data.articles);
      setCurrentIndex(0);
    } catch (error) {
      console.error('Error fetching news:', error);
    } finally {
      setLoading(false);
    }
  }, [BACKEND_URL, language, category]);

  // Trigger manual news fetch
  const triggerNewsFetch = async () => {
    try {
      setLoading(true);
      await fetch(`${BACKEND_URL}/api/fetch-news`, { method: 'POST' });
      // Wait a bit then refresh
      setTimeout(() => {
        fetchNews();
      }, 8000);
    } catch (error) {
      console.error('Error triggering news fetch:', error);
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchNews();
  }, [fetchNews]);

  // Navigation functions
  const nextCard = () => {
    if (currentIndex < articles.length - 1 && !isSwipeAnimating) {
      setIsSwipeAnimating(true);
      setSwipeDirection('up');
      setTimeout(() => {
        setCurrentIndex(prev => prev + 1);
        setIsSwipeAnimating(false);
        setSwipeDirection('');
      }, 300);
    }
  };

  const prevCard = () => {
    if (currentIndex > 0 && !isSwipeAnimating) {
      setIsSwipeAnimating(true);
      setSwipeDirection('down');
      setTimeout(() => {
        setCurrentIndex(prev => prev - 1);
        setIsSwipeAnimating(false);
        setSwipeDirection('');
      }, 300);
    }
  };

  // Keyboard navigation
  useEffect(() => {
    const handleKeyPress = (e) => {
      if (e.key === 'ArrowUp' || e.key === ' ') {
        e.preventDefault();
        nextCard();
      } else if (e.key === 'ArrowDown') {
        e.preventDefault();
        prevCard();
      }
    };

    window.addEventListener('keydown', handleKeyPress);
    return () => window.removeEventListener('keydown', handleKeyPress);
  }, [currentIndex, articles.length, isSwipeAnimating]);

  // Touch/Swipe handling
  const [touchStart, setTouchStart] = useState(null);
  const [touchEnd, setTouchEnd] = useState(null);

  const minSwipeDistance = 50;

  const onTouchStart = (e) => {
    setTouchEnd(null);
    setTouchStart(e.targetTouches[0].clientY);
  };

  const onTouchMove = (e) => {
    setTouchEnd(e.targetTouches[0].clientY);
  };

  const onTouchEnd = () => {
    if (!touchStart || !touchEnd) return;
    const distance = touchStart - touchEnd;
    const isUpSwipe = distance > minSwipeDistance;
    const isDownSwipe = distance < -minSwipeDistance;

    if (isUpSwipe) {
      nextCard();
    }
    if (isDownSwipe) {
      prevCard();
    }
  };

  const formatTimeAgo = (dateString) => {
    const now = new Date();
    const published = new Date(dateString);
    const diffInMinutes = Math.floor((now - published) / (1000 * 60));
    
    if (diffInMinutes < 60) {
      return `${diffInMinutes}m ago`;
    } else if (diffInMinutes < 1440) {
      return `${Math.floor(diffInMinutes / 60)}h ago`;
    } else {
      return `${Math.floor(diffInMinutes / 1440)}d ago`;
    }
  };

  const shareArticle = (article) => {
    if (navigator.share) {
      navigator.share({
        title: article.title,
        text: article.summary,
        url: article.source_url,
      });
    } else {
      // Fallback for browsers that don't support Web Share API
      const text = `${article.title}\n\n${article.summary}\n\nRead more: ${article.source_url}`;
      navigator.clipboard.writeText(text);
      alert('Article copied to clipboard!');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-900 via-purple-900 to-pink-900 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-white mx-auto mb-4"></div>
          <p className="text-white text-lg">Loading Nepal 60 News...</p>
        </div>
      </div>
    );
  }

  if (articles.length === 0) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-indigo-900 via-purple-900 to-pink-900 flex items-center justify-center">
        <div className="text-center text-white p-8 max-w-md mx-auto">
          <div className="text-6xl mb-4">📰</div>
          <h2 className="text-2xl font-bold mb-4">No news available</h2>
          <p className="text-gray-300 mb-6">We're fetching the latest news from Nepal. Please wait a moment.</p>
          <button 
            onClick={triggerNewsFetch}
            className="bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 px-6 rounded-lg transition-colors"
          >
            Fetch Latest News
          </button>
        </div>
      </div>
    );
  }

  const currentArticle = articles[currentIndex];

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-900 via-purple-900 to-pink-900 text-white">
      {/* Header */}
      <div className="fixed top-0 left-0 right-0 z-50 bg-black bg-opacity-20 backdrop-blur-md">
        <div className="flex items-center justify-between p-4">
          <div className="flex items-center space-x-2">
            <div className="text-2xl font-bold bg-gradient-to-r from-yellow-400 to-orange-500 bg-clip-text text-transparent">
              Nepal 60
            </div>
            <div className="text-xs text-gray-300">News in 60 words</div>
          </div>
          
          <div className="flex items-center space-x-3">
            {/* Language Toggle */}
            <div className="flex bg-white bg-opacity-20 rounded-full p-1">
              <button
                onClick={() => setLanguage('np')}
                className={`px-3 py-1 rounded-full text-xs font-semibold transition-colors ${
                  language === 'np' 
                    ? 'bg-white text-purple-900' 
                    : 'text-white hover:bg-white hover:bg-opacity-20'
                }`}
              >
                नेपाली
              </button>
              <button
                onClick={() => setLanguage('en')}
                className={`px-3 py-1 rounded-full text-xs font-semibold transition-colors ${
                  language === 'en' 
                    ? 'bg-white text-purple-900' 
                    : 'text-white hover:bg-white hover:bg-opacity-20'
                }`}
              >
                EN
              </button>
            </div>
            
            {/* Progress indicator */}
            <div className="text-xs text-gray-300">
              {currentIndex + 1}/{articles.length}
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div 
        className={`pt-20 pb-8 px-4 min-h-screen flex items-center justify-center transition-transform duration-300 ${
          swipeDirection === 'up' ? 'transform -translate-y-full opacity-0' :
          swipeDirection === 'down' ? 'transform translate-y-full opacity-0' : ''
        }`}
        onTouchStart={onTouchStart}
        onTouchMove={onTouchMove}
        onTouchEnd={onTouchEnd}
      >
        <div className="max-w-md w-full mx-auto">
          {/* News Card */}
          <div className="relative bg-white bg-opacity-10 backdrop-blur-lg rounded-3xl overflow-hidden shadow-2xl border border-white border-opacity-20">
            {/* Image */}
            {currentArticle.image_url && (
              <div className="h-48 overflow-hidden">
                <img 
                  src={currentArticle.image_url} 
                  alt={currentArticle.title}
                  className="w-full h-full object-cover"
                  onError={(e) => {
                    e.target.style.display = 'none';
                  }}
                />
              </div>
            )}
            
            {/* Content */}
            <div className="p-6">
              {/* Category Badge */}
              <div className="inline-block bg-gradient-to-r from-yellow-400 to-orange-500 text-black text-xs font-semibold px-3 py-1 rounded-full mb-3 uppercase tracking-wide">
                {currentArticle.category}
              </div>
              
              {/* Title */}
              <h1 className="text-xl font-bold mb-4 leading-tight">
                {currentArticle.title}
              </h1>
              
              {/* Summary */}
              <div className="text-gray-200 text-base leading-relaxed mb-6 font-medium">
                {currentArticle.summary}
              </div>
              
              {/* Footer */}
              <div className="flex items-center justify-between text-sm text-gray-300">
                <div className="flex items-center space-x-2">
                  <span className="font-semibold">{currentArticle.source}</span>
                  <span>•</span>
                  <span>{formatTimeAgo(currentArticle.published_at)}</span>
                </div>
                
                <div className="flex space-x-3">
                  <button 
                    onClick={() => shareArticle(currentArticle)}
                    className="hover:text-white transition-colors"
                    title="Share article"
                  >
                    📤
                  </button>
                  <a 
                    href={currentArticle.source_url} 
                    target="_blank" 
                    rel="noopener noreferrer"
                    className="hover:text-white transition-colors"
                    title="Read full article"
                  >
                    🔗
                  </a>
                </div>
              </div>
            </div>
          </div>
          
          {/* Navigation Hints */}
          <div className="flex items-center justify-between mt-6 px-4">
            <button 
              onClick={prevCard}
              disabled={currentIndex === 0}
              className={`flex items-center space-x-2 text-sm transition-colors ${
                currentIndex === 0 
                  ? 'text-gray-500 cursor-not-allowed' 
                  : 'text-gray-300 hover:text-white'
              }`}
            >
              <span>↓</span>
              <span>Previous</span>
            </button>
            
            <div className="text-center text-xs text-gray-400">
              <p>Swipe up for next • Space/↑</p>
              <p>Swipe down for previous • ↓</p>
            </div>
            
            <button 
              onClick={nextCard}
              disabled={currentIndex >= articles.length - 1}
              className={`flex items-center space-x-2 text-sm transition-colors ${
                currentIndex >= articles.length - 1
                  ? 'text-gray-500 cursor-not-allowed' 
                  : 'text-gray-300 hover:text-white'
              }`}
            >
              <span>Next</span>
              <span>↑</span>
            </button>
          </div>
        </div>
      </div>
      
      {/* Floating Action Button */}
      <button 
        onClick={triggerNewsFetch}
        className="fixed bottom-6 right-6 bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 text-white p-4 rounded-full shadow-lg transition-all transform hover:scale-110"
        title="Fetch latest news"
      >
        🔄
      </button>
    </div>
  );
}

export default App;