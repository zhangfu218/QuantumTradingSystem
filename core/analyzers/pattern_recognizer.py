import pandas as pd
import numpy as np
from typing import Dict, List, Any

class AdvancedPatternRecognizer:
    """高级技术形态识别器"""
    
    def __init__(self):
        self.patterns = self.initialize_patterns()
    
    def initialize_patterns(self) -> Dict[str, Dict]:
        return {
            'reversal': {
                'head_shoulders': self.detect_head_shoulders,
                'double_top': self.detect_double_top,
                'double_bottom': self.detect_double_bottom
            },
            'continuation': {
                'triangle': self.detect_triangle,
                'flag': self.detect_flag
            }
        }
    
    def detect_all_patterns(self, price_data: pd.DataFrame) -> List[Dict]:
        detected_patterns = []
        
        for category, patterns in self.patterns.items():
            for pattern_name, detector in patterns.items():
                try:
                    result = detector(price_data)
                    if result['detected']:
                        detected_patterns.append({
                            'category': category,
                            'name': pattern_name,
                            'confidence': result['confidence'],
                            'direction': result.get('direction', 'neutral')
                        })
                except Exception:
                    continue
        
        detected_patterns.sort(key=lambda x: x['confidence'], reverse=True)
        return detected_patterns
    
    def detect_head_shoulders(self, data: pd.DataFrame) -> Dict[str, Any]:
        highs = data['high'].values
        
        if len(highs) < 10:
            return {'detected': False, 'confidence': 0.0}
        
        # 简化实现：寻找三个峰值
        peaks = []
        for i in range(1, len(highs)-1):
            if highs[i] > highs[i-1] and highs[i] > highs[i+1]:
                peaks.append((i, highs[i]))
        
        if len(peaks) >= 3:
            # 检查头肩顶模式
            peaks_sorted = sorted(peaks, key=lambda x: x[1])
            head = peaks_sorted[-1]
            shoulders = [p for p in peaks_sorted if p != head][-2:]
            
            if len(shoulders) == 2:
                confidence = 0.7
                return {
                    'detected': True,
                    'confidence': confidence,
                    'direction': 'bearish'
                }
        
        return {'detected': False, 'confidence': 0.0}
    
    def detect_double_top(self, data: pd.DataFrame) -> Dict[str, Any]:
        highs = data['high'].values
        
        if len(highs) < 10:
            return {'detected': False, 'confidence': 0.0}
        
        peaks = []
        for i in range(1, len(highs)-1):
            if highs[i] > highs[i-1] and highs[i] > highs[i+1]:
                peaks.append((i, highs[i]))
        
        if len(peaks) >= 2:
            last_two_peaks = sorted(peaks, key=lambda x: x[0])[-2:]
            p1_val = last_two_peaks[0][1]
            p2_val = last_two_peaks[1][1]
            
            if abs(p1_val - p2_val) / max(p1_val, p2_val) < 0.02:  # 两个峰值接近
                return {
                    'detected': True,
                    'confidence': 0.75,
                    'direction': 'bearish'
                }
        
        return {'detected': False, 'confidence': 0.0}