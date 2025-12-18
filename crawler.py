"""
Веб-краулер на Python
Поддерживает обход страниц, извлечение ссылок и сохранение данных
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from collections import deque
import time
import json
import argparse


class WebCrawler:
    def __init__(self, base_url: str, max_pages: int = 50, delay: float = 1.0):
        """
        Инициализация краулера
        
        Args:
            base_url: Начальный URL для обхода
            max_pages: Максимальное количество страниц
            delay: Задержка между запросами (секунды)
        """
        self.base_url = base_url
        self.max_pages = max_pages
        self.delay = delay
        self.visited = set()
        self.to_visit = deque([base_url])
        self.data = []
        self.domain = urlparse(base_url).netloc
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def is_valid_url(self, url: str) -> bool:
        """Проверка валидности URL (тот же домен)"""
        parsed = urlparse(url)
        return parsed.netloc == self.domain and parsed.scheme in ('http', 'https')

    def extract_links(self, soup: BeautifulSoup, current_url: str) -> list:
        """Извлечение ссылок со страницы"""
        links = []
        for anchor in soup.find_all('a', href=True):
            href = anchor['href']
            full_url = urljoin(current_url, href)
            full_url = full_url.split('#')[0]  # Удаляем якоря
            
            if self.is_valid_url(full_url) and full_url not in self.visited:
                links.append(full_url)
        return links

    def extract_page_data(self, url: str, soup: BeautifulSoup) -> dict:
        """Извлечение данных со страницы"""
        title = soup.find('title')
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        
        # Извлекаем текст из основных тегов
        text_content = []
        for tag in soup.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6']):
            text = tag.get_text(strip=True)
            if text:
                text_content.append(text)
        
        return {
            'url': url,
            'title': title.get_text(strip=True) if title else '',
            'description': meta_desc['content'] if meta_desc else '',
            'headings': [h.get_text(strip=True) for h in soup.find_all(['h1', 'h2', 'h3'])],
            'text_preview': ' '.join(text_content[:5])[:500]
        }

    def crawl_page(self, url: str) -> bool:
        """Обход одной страницы"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            if 'text/html' not in response.headers.get('Content-Type', ''):
                return False
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Извлекаем данные
            page_data = self.extract_page_data(url, soup)
            self.data.append(page_data)
            
            # Извлекаем и добавляем новые ссылки
            new_links = self.extract_links(soup, url)
            for link in new_links:
                if link not in self.visited:
                    self.to_visit.append(link)
            
            print(f"[OK] {url} (найдено ссылок: {len(new_links)})")
            return True
            
        except requests.RequestException as e:
            print(f"[ERR] {url}: {e}")
            return False

    def crawl(self) -> list:
        """Запуск краулера"""
        print(f"Начинаем обход: {self.base_url}")
        print(f"Максимум страниц: {self.max_pages}\n")
        
        while self.to_visit and len(self.visited) < self.max_pages:
            url = self.to_visit.popleft()
            
            if url in self.visited:
                continue
            
            self.visited.add(url)
            self.crawl_page(url)
            time.sleep(self.delay)
        
        print(f"\nЗавершено! Обработано страниц: {len(self.visited)}")
        return self.data

    def save_results(self, filename: str = 'results.json'):
        """Сохранение результатов в JSON"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)
        print(f"Результаты сохранены в {filename}")


def main():
    parser = argparse.ArgumentParser(description='Веб-краулер')
    parser.add_argument('url', help='Начальный URL для обхода')
    parser.add_argument('-m', '--max-pages', type=int, default=50, help='Максимум страниц (по умолчанию: 50)')
    parser.add_argument('-d', '--delay', type=float, default=1.0, help='Задержка между запросами в секундах')
    parser.add_argument('-o', '--output', default='results.json', help='Файл для сохранения результатов')
    
    args = parser.parse_args()
    
    crawler = WebCrawler(args.url, args.max_pages, args.delay)
    crawler.crawl()
    crawler.save_results(args.output)


if __name__ == '__main__':
    main()

