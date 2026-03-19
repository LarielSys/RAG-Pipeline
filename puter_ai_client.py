"""
Puter.js AI Client - Free OpenAI API Alternative
Provides free, unlimited access to GPT-5.1, GPT-5, GPT-4o, o1, o3, and DALL-E
No API keys needed - users cover compute costs through their Puter accounts
"""

import requests
import base64
import json
from typing import Optional, Dict, List, Any


class PuterAIClient:
    """Client for Puter.js AI API - Free OpenAI models without API keys"""
    
    def __init__(self):
        """Initialize Puter AI client"""
        self.base_url = "https://api.puter.com/v2"
        self.available_models = {
            'gpt-5.1': 'Latest GPT-5.1 model',
            'gpt-5': 'GPT-5 model',
            'gpt-4o': 'GPT-4o optimized',
            'gpt-4.1': 'GPT-4.1 model',
            'o1': 'o1 reasoning model',
            'o3': 'o3 advanced model',
            'gpt-5-nano': 'Lightweight GPT-5 nano',
            'dall-e': 'DALL-E image generation'
        }
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        })
    
    def chat(self, 
             messages: List[Dict[str, str]], 
             model: str = 'gpt-5-nano',
             max_tokens: int = 4096,
             temperature: float = 0.7,
             image_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Send chat request to Puter AI
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (default: gpt-5-nano)
            max_tokens: Maximum tokens in response
            temperature: Response randomness (0.0-1.0)
            image_path: Optional path to image for vision analysis
            
        Returns:
            Response dict with 'content' and 'usage' info
        """
        try:
            # Prepare request payload
            payload = {
                'model': model,
                'messages': messages,
                'max_tokens': max_tokens,
                'temperature': temperature
            }
            
            # Add image if provided (for vision models)
            if image_path:
                try:
                    with open(image_path, 'rb') as f:
                        image_data = base64.b64encode(f.read()).decode('utf-8')
                    
                    # Add image to last message
                    if messages:
                        last_message = messages[-1]
                        if isinstance(last_message['content'], str):
                            last_message['content'] = [
                                {'type': 'text', 'text': last_message['content']},
                                {'type': 'image_url', 'image_url': {'url': f'data:image/jpeg;base64,{image_data}'}}
                            ]
                except Exception as e:
                    print(f"Warning: Could not load image: {e}")
            
            # Send request to Puter API
            response = self.session.post(
                f"{self.base_url}/ai/chat",
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                return {
                    'success': True,
                    'content': result.get('choices', [{}])[0].get('message', {}).get('content', ''),
                    'model': result.get('model', model),
                    'usage': result.get('usage', {}),
                    'raw_response': result
                }
            else:
                return {
                    'success': False,
                    'error': f"HTTP {response.status_code}: {response.text}",
                    'content': None
                }
                
        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': 'Request timed out',
                'content': None
            }
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f'Request failed: {str(e)}',
                'content': None
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Unexpected error: {str(e)}',
                'content': None
            }
    
    def analyze_chart(self, 
                      image_path: str, 
                      prompt: str,
                      model: str = 'gpt-4o') -> Dict[str, Any]:
        """
        Analyze trading chart image with AI vision
        
        Args:
            image_path: Path to chart screenshot
            prompt: Analysis instructions
            model: Vision-capable model (gpt-4o, gpt-5, gpt-5.1)
            
        Returns:
            Analysis result dict
        """
        messages = [
            {
                'role': 'user',
                'content': prompt
            }
        ]
        
        return self.chat(
            messages=messages,
            model=model,
            image_path=image_path,
            max_tokens=2000
        )
    
    def get_trading_signal(self,
                           image_path: str,
                           symbol: str,
                           strategy: str = 'AGGRESSIVE') -> Dict[str, Any]:
        """
        Get trading signal from chart analysis
        
        Args:
            image_path: Path to chart screenshot
            symbol: Trading symbol (e.g., 'ES', 'BTC/USD')
            strategy: Trading strategy (AGGRESSIVE, MODERATE, CONSERVATIVE)
            
        Returns:
            Trading signal dict with action, entry, stop, target
        """
        prompt = f"""You are analyzing a {symbol} trading chart.

Strategy: {strategy}

Analyze the chart and provide a trading decision in this EXACT format:

SIGNAL: [BUY/SELL/HOLD/CLOSE]
ENTRY: [price]
STOP: [stop loss price]
TARGET: [take profit price]
CONFIDENCE: [1-10]
REASON: [brief explanation]

Focus on:
- Key support/resistance levels
- Trend direction and momentum
- Candlestick patterns
- Volume if visible
- Risk/reward ratio

Be decisive and specific with prices."""

        result = self.analyze_chart(image_path, prompt, model='gpt-5')
        
        if result['success']:
            # Parse trading signal from response
            content = result['content']
            signal_data = self._parse_trading_signal(content)
            signal_data['raw_analysis'] = content
            return signal_data
        else:
            return {
                'success': False,
                'error': result.get('error', 'Unknown error'),
                'signal': 'HOLD',
                'entry': 0,
                'stop': 0,
                'target': 0,
                'confidence': 0
            }
    
    def _parse_trading_signal(self, content: str) -> Dict[str, Any]:
        """Parse structured trading signal from AI response"""
        try:
            lines = content.strip().split('\n')
            signal_data = {
                'success': True,
                'signal': 'HOLD',
                'entry': 0.0,
                'stop': 0.0,
                'target': 0.0,
                'confidence': 5,
                'reason': ''
            }
            
            for line in lines:
                line = line.strip()
                if line.startswith('SIGNAL:'):
                    signal_data['signal'] = line.split(':', 1)[1].strip().upper()
                elif line.startswith('ENTRY:'):
                    try:
                        signal_data['entry'] = float(line.split(':', 1)[1].strip().replace('$', '').replace(',', ''))
                    except:
                        pass
                elif line.startswith('STOP:'):
                    try:
                        signal_data['stop'] = float(line.split(':', 1)[1].strip().replace('$', '').replace(',', ''))
                    except:
                        pass
                elif line.startswith('TARGET:'):
                    try:
                        signal_data['target'] = float(line.split(':', 1)[1].strip().replace('$', '').replace(',', ''))
                    except:
                        pass
                elif line.startswith('CONFIDENCE:'):
                    try:
                        signal_data['confidence'] = int(line.split(':', 1)[1].strip().split('/')[0])
                    except:
                        pass
                elif line.startswith('REASON:'):
                    signal_data['reason'] = line.split(':', 1)[1].strip()
            
            return signal_data
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Failed to parse signal: {str(e)}',
                'signal': 'HOLD',
                'entry': 0.0,
                'stop': 0.0,
                'target': 0.0,
                'confidence': 0,
                'reason': ''
            }
    
    def list_models(self) -> Dict[str, str]:
        """Get available models"""
        return self.available_models.copy()
    
    def test_connection(self) -> bool:
        """Test if Puter API is accessible"""
        try:
            result = self.chat(
                messages=[{'role': 'user', 'content': 'Hi'}],
                model='gpt-5-nano',
                max_tokens=10
            )
            return result['success']
        except:
            return False


# Example usage for testing
if __name__ == '__main__':
    print("🚀 Puter AI Client Test")
    print("=" * 50)
    
    client = PuterAIClient()
    
    # Test connection
    print("\n1️⃣ Testing connection...")
    if client.test_connection():
        print("✅ Connected to Puter AI API")
    else:
        print("❌ Connection failed")
        exit(1)
    
    # List available models
    print("\n2️⃣ Available models:")
    for model, desc in client.list_models().items():
        print(f"  • {model}: {desc}")
    
    # Test simple chat
    print("\n3️⃣ Testing chat completion...")
    result = client.chat(
        messages=[
            {'role': 'user', 'content': 'What are the key levels to watch when day trading ES futures?'}
        ],
        model='gpt-5-nano'
    )
    
    if result['success']:
        print(f"✅ Response received:")
        print(f"  {result['content'][:200]}...")
        print(f"  Tokens used: {result.get('usage', {}).get('total_tokens', 'N/A')}")
    else:
        print(f"❌ Error: {result['error']}")
    
    print("\n" + "=" * 50)
    print("✨ Test complete!")
