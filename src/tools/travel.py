import json
import os
import requests

try:
    from duckduckgo_search import DDGS
except ImportError:
    DDGS = None

RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY", "d63efdda23msh1e3c6eeca82187cp19a867jsn0389fd439437")

def check_weather(location: str, date: str) -> str:
    """Sử dụng dữ liệu mẫu (Mock Data) thay cho API thực"""
    loc_key = location.lower().strip()
    
    mock_db = {
        "hà nội": {"temperature": 22, "condition": "Mát mẻ, có sương mù nhẹ", "humidity": "70%"},
        "đà nẵng": {"temperature": 28, "condition": "Nắng đẹp, trời trong", "humidity": "65%"},
        "hồ chí minh": {"temperature": 33, "condition": "Nắng nóng, chiều tối có mưa rào", "humidity": "80%"}
    }
    
    # Tìm kiếm gần đúng
    weather = mock_db.get("hà nội") # default
    for k, v in mock_db.items():
        if k in loc_key:
            weather = v
            break
            
    return json.dumps({
        "status": "success",
        "location": location,
        "date": date,
        "weather": weather
    }, ensure_ascii=False)

def search_flights(origin: str, destination: str, date: str) -> str:
    """Sử dụng dữ liệu mẫu (Mock Data) thay cho API thực"""
    mock_db = {
        "HAN-DAD": [
            {"airline": "Vietjet Air", "price_vnd": 1200000, "time": "08:00 AM", "duration": "1h 20m"},
            {"airline": "Vietnam Airlines", "price_vnd": 2500000, "time": "10:30 AM", "duration": "1h 25m"}
        ],
        "HAN-SGN": [
            {"airline": "Bamboo Airways", "price_vnd": 1800000, "time": "09:00 AM", "duration": "2h 10m"},
            {"airline": "Vietjet Air", "price_vnd": 1500000, "time": "14:00 PM", "duration": "2h 15m"}
        ]
    }
    
    route = f"{origin}-{destination}".upper()
    flights = mock_db.get(route, [{"airline": "Hãng bay ảo (Mock)", "price_vnd": 1000000, "time": "12:00 PM"}])
    
    return json.dumps({
        "status": "success",
        "origin": origin,
        "destination": destination,
        "date": date,
        "best_flight": flights[0] # Chỉ lấy chuyến bay rẻ nhất cho đơn giản
    }, ensure_ascii=False)

def web_search(query: str) -> str:
    """Sử dụng dữ liệu mẫu (Mock Data) thay cho API thực"""
    q = query.lower()
    
    if "khách sạn" in q and "đà nẵng" in q:
        results = "1. Khách sạn Mường Thanh Đà Nẵng: 800,000 VNĐ/đêm.\n2. Hilton Đà Nẵng: 2,000,000 VNĐ/đêm."
    elif "khách sạn" in q and ("hồ chí minh" in q or "sgn" in q):
        results = "1. Khách sạn Caravelle Sài Gòn: 2,500,000 VNĐ/đêm.\n2. Rex Hotel: 1,800,000 VNĐ/đêm."
    else:
        results = "Kết quả tìm kiếm mẫu: Dữ liệu này được lấy từ Mock Data. Không tìm thấy thông tin chính xác cho truy vấn của bạn."
        
    return json.dumps({
        "status": "success", 
        "query": query,
        "results": results
    }, ensure_ascii=False)

def get_travel_tools() -> list:
    """Returns the schema for the real APIs to be injected into the LLM prompt."""
    return [
        {
            "name": "check_weather",
            "description": "Kiểm tra thời tiết hiện tại bằng Open-Meteo API. Tham số (JSON): location (tên thành phố, string), date (ngày, string).",
            "function": check_weather
        },
        {
            "name": "search_flights",
            "description": "Tìm chuyến bay qua Google Flights API. BẮT BUỘC sử dụng Mã IATA cho origin và destination (VD: Hà Nội=HAN, Đà Nẵng=DAD). Tham số (JSON): origin (string, IATA code), destination (string, IATA code), date (string format YYYY-MM-DD).",
            "function": search_flights
        },
        {
            "name": "web_search",
            "description": "Tìm kiếm trên mạng. BẮT BUỘC DÙNG TOOL NÀY ĐỂ TÌM GIÁ PHÒNG KHÁCH SẠN. Tham số (JSON): query (string - ví dụ 'giá phòng khách sạn Đà Nẵng dưới 1 triệu VNĐ').",
            "function": web_search
        }
    ]
