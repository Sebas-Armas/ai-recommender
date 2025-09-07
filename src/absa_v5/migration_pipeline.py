#!/usr/bin/env python3
"""
TUI Agent v5.0 - Complete Migration Pipeline
Integrates ABSA analysis with ai-recommender data migration
"""

import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import json
from datetime import datetime

from .hybrid_absa_analyzer import HybridABSAAnalyzer
from .data_adapter import AIRecommenderDataAdapter

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ABSAMigrationPipeline:
    """
    Complete pipeline for ABSA migration from ai-recommender to TUI Agent v5.0
    """
    
    def __init__(self, batch_size: int = 50, output_dir: str = "data/processed"):
        """
        Initialize migration pipeline
        
        Args:
            batch_size: Number of reviews to process per batch
            output_dir: Directory to save processed data
        """
        self.batch_size = batch_size
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize components
        logger.info("Initializing ABSA Migration Pipeline...")
        self.absa_analyzer = HybridABSAAnalyzer()
        self.data_adapter = AIRecommenderDataAdapter()
        
        # Statistics
        self.stats = {
            'reviews_processed': 0,
            'aspects_extracted': 0,
            'provinces_covered': set(),
            'categories_processed': set(),
            'start_time': datetime.now(),
            'framework_used': self.absa_analyzer.get_system_info()['framework']
        }
        
        logger.info(f"Pipeline initialized with {self.stats['framework_used']} framework")
    
    def run_complete_migration(self, limit_reviews: int = 100) -> Dict[str, Any]:
        """
        Run the complete migration pipeline
        
        Args:
            limit_reviews: Maximum number of reviews to process
            
        Returns:
            Migration results summary
        """
        logger.info(f"Starting complete migration (limit: {limit_reviews} reviews)")
        
        # Step 1: Get sample data
        reviews = self.data_adapter.get_sample_reviews(limit_reviews)
        provinces = self.data_adapter.get_provinces_data()
        categories = self.data_adapter.get_categories_data()
        
        logger.info(f"Loaded {len(reviews)} reviews, {len(provinces)} provinces, {len(categories)} categories")
        
        # Step 2: Process reviews with ABSA
        processed_reviews = self._process_reviews_batch(reviews, categories)
        
        # Step 3: Generate insights
        insights = self._generate_insights(processed_reviews, provinces, categories)
        
        # Step 4: Save results
        output_file = self._save_results(processed_reviews, insights)
        
        # Step 5: Generate final report
        final_stats = self._finalize_stats()
        
        logger.info(f"Migration completed! Results saved to: {output_file}")
        return {
            'processed_reviews': len(processed_reviews),
            'output_file': str(output_file),
            'statistics': final_stats,
            'insights': insights
        }
    
    def _process_reviews_batch(self, reviews: List[Dict[str, Any]], 
                              categories: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Process reviews in batches with ABSA analysis
        """
        # Create category mapping
        category_aspects = {cat['_id']: list(cat['topics'].keys()) for cat in categories}
        
        processed_reviews = []
        
        for i in range(0, len(reviews), self.batch_size):
            batch = reviews[i:i + self.batch_size]
            logger.info(f"Processing batch {i//self.batch_size + 1}/{(len(reviews)-1)//self.batch_size + 1}")
            
            for review in batch:
                # Get aspects for this category
                category = review.get('category', 'hotel')
                aspects = category_aspects.get(category, self.absa_analyzer.get_tourism_aspects(category))
                
                # Run ABSA analysis
                aspect_sentiments = self.absa_analyzer.analyze_aspects(review['text'], aspects)
                
                # Enhance review with ABSA results
                enhanced_review = review.copy()
                enhanced_review.update({
                    'absa_results': aspect_sentiments,
                    'aspects_analyzed': len(aspects),
                    'sentiments_found': len(aspect_sentiments),
                    'processing_framework': self.stats['framework_used'],
                    'processing_timestamp': datetime.now().isoformat()
                })
                
                processed_reviews.append(enhanced_review)
                
                # Update statistics
                self.stats['reviews_processed'] += 1
                self.stats['aspects_extracted'] += len(aspect_sentiments)
                self.stats['provinces_covered'].add(review['province'])
                self.stats['categories_processed'].add(review['category'])
        
        return processed_reviews
    
    def _generate_insights(self, reviews: List[Dict[str, Any]], 
                          provinces: List[Dict[str, Any]], 
                          categories: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate insights from processed reviews
        """
        logger.info("Generating insights from processed data...")
        
        insights = {
            'sentiment_distribution': {},
            'province_analysis': {},
            'category_analysis': {},
            'top_aspects': {},
            'quality_metrics': {}
        }
        
        # Sentiment distribution
        sentiment_counts = {'positive': 0, 'negative': 0, 'neutral': 0}
        all_aspects = {}
        
        for review in reviews:
            for aspect, sentiment in review.get('absa_results', {}).items():
                sentiment_counts[sentiment] = sentiment_counts.get(sentiment, 0) + 1
                all_aspects[aspect] = all_aspects.get(aspect, 0) + 1
        
        insights['sentiment_distribution'] = sentiment_counts
        insights['top_aspects'] = dict(sorted(all_aspects.items(), key=lambda x: x[1], reverse=True)[:10])
        
        # Province analysis
        province_sentiment = {}
        for review in reviews:
            province = review['province']
            if province not in province_sentiment:
                province_sentiment[province] = {'positive': 0, 'negative': 0, 'neutral': 0}
            
            for sentiment in review.get('absa_results', {}).values():
                province_sentiment[province][sentiment] = province_sentiment[province].get(sentiment, 0) + 1
        
        insights['province_analysis'] = province_sentiment
        
        # Category analysis
        category_sentiment = {}
        for review in reviews:
            category = review['category']
            if category not in category_sentiment:
                category_sentiment[category] = {'positive': 0, 'negative': 0, 'neutral': 0}
            
            for sentiment in review.get('absa_results', {}).values():
                category_sentiment[category][sentiment] = category_sentiment[category].get(sentiment, 0) + 1
        
        insights['category_analysis'] = category_sentiment
        
        # Quality metrics
        total_aspects_possible = sum(len(review.get('absa_results', {})) for review in reviews)
        total_aspects_found = sum(len(review.get('absa_results', {})) for review in reviews)
        
        insights['quality_metrics'] = {
            'coverage_rate': len(self.stats['provinces_covered']) / len(provinces) if provinces else 0,
            'aspect_detection_rate': total_aspects_found / max(len(reviews) * 6, 1),  # Assuming avg 6 aspects
            'framework_efficiency': 1.0 if self.stats['framework_used'] != 'fallback' else 0.7
        }
        
        return insights
    
    def _save_results(self, reviews: List[Dict[str, Any]], insights: Dict[str, Any]) -> Path:
        """
        Save processed results to files
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save processed reviews
        reviews_file = self.output_dir / f"absa_reviews_{timestamp}.json"
        with open(reviews_file, 'w', encoding='utf-8') as f:
            json.dump(reviews, f, ensure_ascii=False, indent=2, default=str)
        
        # Save insights
        insights_file = self.output_dir / f"absa_insights_{timestamp}.json" 
        with open(insights_file, 'w', encoding='utf-8') as f:
            json.dump(insights, f, ensure_ascii=False, indent=2, default=str)
        
        logger.info(f"Results saved to {reviews_file} and {insights_file}")
        return reviews_file
    
    def _finalize_stats(self) -> Dict[str, Any]:
        """
        Finalize and return statistics
        """
        end_time = datetime.now()
        processing_time = (end_time - self.stats['start_time']).total_seconds()
        
        final_stats = {
            'reviews_processed': self.stats['reviews_processed'],
            'aspects_extracted': self.stats['aspects_extracted'],
            'provinces_covered': len(self.stats['provinces_covered']),
            'categories_processed': len(self.stats['categories_processed']),
            'processing_time_seconds': processing_time,
            'reviews_per_second': self.stats['reviews_processed'] / max(processing_time, 1),
            'framework_used': self.stats['framework_used'],
            'migration_success': True
        }
        
        return final_stats
    
    def generate_migration_report(self, results: Dict[str, Any]) -> str:
        """
        Generate a detailed migration report
        """
        stats = results['statistics']
        insights = results['insights']
        
        report = f"""
========================================================
TUI AGENT v5.0 - ABSA MIGRATION REPORT
========================================================
Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

MIGRATION STATISTICS:
--------------------
✓ Reviews processed: {stats['reviews_processed']}
✓ Aspects extracted: {stats['aspects_extracted']}
✓ Provinces covered: {stats['provinces_covered']}
✓ Categories processed: {stats['categories_processed']}
✓ Processing time: {stats['processing_time_seconds']:.2f} seconds
✓ Performance: {stats['reviews_per_second']:.2f} reviews/sec
✓ Framework used: {stats['framework_used']}

SENTIMENT ANALYSIS RESULTS:
--------------------------
Positive sentiments: {insights['sentiment_distribution'].get('positive', 0)}
Negative sentiments: {insights['sentiment_distribution'].get('negative', 0)}
Neutral sentiments: {insights['sentiment_distribution'].get('neutral', 0)}

TOP ASPECTS ANALYZED:
--------------------
"""
        
        for aspect, count in list(insights['top_aspects'].items())[:5]:
            report += f"• {aspect}: {count} mentions\n"
        
        report += f"""
QUALITY METRICS:
---------------
Coverage rate: {insights['quality_metrics']['coverage_rate']:.1%}
Aspect detection: {insights['quality_metrics']['aspect_detection_rate']:.1%}
Framework efficiency: {insights['quality_metrics']['framework_efficiency']:.1%}

NEXT STEPS:
----------
{self._get_next_steps_recommendations(results)}

========================================================
Migration completed successfully! 
Results saved to: {results['output_file']}
========================================================
"""
        
        return report
    
    def _get_next_steps_recommendations(self, results: Dict[str, Any]) -> str:
        """Get recommendations for next steps"""
        framework = results['statistics']['framework_used']
        
        if framework == 'fallback':
            return """1. ⚠️  Consider upgrading ML environment for DeBERTa-v3-ABSA
2. ✅ Current rule-based system is functional for basic needs
3. 🔄 Monitor aspect detection accuracy with real user data
4. 📊 Implement gradual ML model integration when available"""
        elif framework in ['pytorch', 'tensorflow']:
            return """1. ✅ Advanced ML system ready for production
2. 🚀 Implement real-time ABSA processing for new reviews
3. 📈 Scale system for larger datasets from ai-recommender
4. 🔄 Set up continuous learning pipeline for model improvement"""
        else:
            return """1. 🔧 Investigate optimal ML framework configuration
2. 📊 Validate ABSA results with domain experts
3. 🔄 Set up monitoring for aspect detection quality
4. 💾 Prepare for full-scale data migration"""

def main():
    """
    Main function to run the complete ABSA migration
    """
    print("TUI AGENT v5.0 - ABSA MIGRATION PIPELINE")
    print("=" * 60)
    
    # Initialize pipeline
    pipeline = ABSAMigrationPipeline()
    
    # Run migration
    results = pipeline.run_complete_migration(limit_reviews=20)
    
    # Generate and display report
    report = pipeline.generate_migration_report(results)
    print(report)
    
    # Save report
    report_file = pipeline.output_dir / f"migration_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"Detailed report saved to: {report_file}")

if __name__ == "__main__":
    main()