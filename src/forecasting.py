"""
Forecasting Module
Uses Prophet for demand forecasting
"""
import pandas as pd
import numpy as np
import logging
from pathlib import Path
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    logging.warning("Prophet not available. Install with: pip install prophet")

logger = logging.getLogger(__name__)


def _simple_trend_forecast(time_series_df: pd.DataFrame, category: str, periods: int = 12) -> pd.DataFrame:
    """Fallback: simple linear trend forecast with monthly frequency.
    Requires at least 6 points; returns empty otherwise.
    """
    try:
        ts = time_series_df.copy()
        if 'category' in ts.columns:
            ts = ts[ts['category'] == category]
        if ts.empty or len(ts) < 6:
            return pd.DataFrame()
        ts = ts.sort_values('date')
        ts['numeric_date'] = range(len(ts))
        x = ts['numeric_date'].values
        y = ts['revenue'].fillna(0).values
        coef = np.polyfit(x, y, 1)
        slope, intercept = coef[0], coef[1]
        last_date = pd.to_datetime(ts['date'].max())
        future = pd.date_range(start=last_date, periods=periods+1, freq='MS')[1:]
        future_numeric = np.arange(len(ts), len(ts)+periods)
        yhat = slope * future_numeric + intercept
        df = pd.DataFrame({
            'ds': future,
            'yhat': yhat,
            # No uncertainty bounds in simple fallback
            'yhat_lower': yhat * 0.95,
            'yhat_upper': yhat * 1.05,
        })
        df['category'] = category
        logger.info(f"Simple trend forecast generated for category: {category}")
        return df
    except Exception as e:
        logger.warning(f"Simple forecast failed for {category}: {e}")
        return pd.DataFrame()


def prepare_prophet_data(time_series_df):
    """
    Prepare data for Prophet forecasting
    
    Args:
        time_series_df: Time series DataFrame with date and revenue
        
    Returns:
        DataFrame in Prophet format (ds, y)
    """
    if time_series_df.empty:
        return pd.DataFrame()
    
    prophet_df = pd.DataFrame({
        'ds': pd.to_datetime(time_series_df['date']),
        'y': time_series_df['revenue'].fillna(0)
    })
    
    prophet_df = prophet_df.sort_values('ds')
    prophet_df = prophet_df[prophet_df['y'] > 0]  # Remove zero/negative values
    
    return prophet_df


def forecast_category_sales(time_series_df, category, periods=12):
    """
    Forecast sales for a specific category
    
    Args:
        time_series_df: Time series DataFrame
        category: Category name
        periods: Number of periods to forecast
        
    Returns:
        Forecast DataFrame
    """
    if not PROPHET_AVAILABLE:
        # Fallback to simple model
        return _simple_trend_forecast(time_series_df, category, periods)
    
    # Filter by category if category column exists
    if 'category' in time_series_df.columns:
        cat_data = time_series_df[time_series_df['category'] == category].copy()
    else:
        cat_data = time_series_df.copy()
    
    if cat_data.empty:
        logger.warning(f"No data for category: {category}")
        # Fallback for insufficient data
        return _simple_trend_forecast(time_series_df, category, periods)
    
    prophet_df = prepare_prophet_data(cat_data)
    
    if len(prophet_df) < 3:
        logger.warning(f"Insufficient data for forecasting category: {category}")
        # Fallback on Prophet errors
        return _simple_trend_forecast(time_series_df, category, periods)
    
    try:
        # Initialize and fit Prophet model
        # Use simpler configuration to avoid stan_backend issues
        model = Prophet(
            yearly_seasonality=False,  # Disable for small datasets
            weekly_seasonality=False,
            daily_seasonality=False,
            seasonality_mode='additive'  # Use additive instead of multiplicative
        )
        
        # Suppress Prophet logs
        import logging
        prophet_logger = logging.getLogger('prophet')
        prophet_logger.setLevel(logging.ERROR)
        prophet_logger = logging.getLogger('cmdstanpy')
        prophet_logger.setLevel(logging.ERROR)
        
        model.fit(prophet_df, verbose=False)
        
        # Create future dataframe
        future = model.make_future_dataframe(periods=periods, freq='MS')
        
        # Forecast
        forecast = model.predict(future)
        
        # Add category column
        forecast['category'] = category
        
        logger.info(f"Forecast generated for category: {category}")
        return forecast
        
    except AttributeError as e:
        if 'stan_backend' in str(e):
            logger.error(f"Prophet compatibility issue for category {category}: {e}")
            logger.info("This may be due to Prophet version incompatibility. Try: pip install --upgrade prophet")
        else:
            logger.error(f"Prophet attribute error for category {category}: {e}")
        return pd.DataFrame()
    except Exception as e:
        logger.error(f"Error forecasting category {category}: {e}")
        logger.debug(f"Exception type: {type(e).__name__}")
        return pd.DataFrame()


def forecast_all_categories(df, time_series_df, periods=12):
    """
    Forecast sales for all categories
    
    Args:
        df: Full sales DataFrame
        time_series_df: Time series DataFrame
        periods: Number of periods to forecast
        
    Returns:
        Dictionary of forecasts by category
    """
    logger.info("Forecasting sales for all categories")
    
    if not PROPHET_AVAILABLE:
        logger.error("Prophet not available")
        return {}
    
    forecasts = {}
    failed_categories = []
    
    if 'category' in df.columns:
        categories = df['category'].dropna().unique()
    else:
        categories = ['All']
    
    for category in categories:
        try:
            forecast = forecast_category_sales(time_series_df, category, periods)
            if not forecast.empty:
                forecasts[category] = forecast
            else:
                failed_categories.append(category)
        except Exception as e:
            logger.warning(f"Failed to forecast category {category}: {e}")
            failed_categories.append(category)
    
    if forecasts:
        logger.info(f"Forecasts generated for {len(forecasts)} categories")
    else:
        logger.warning(f"Could not generate forecasts for any categories")
        if failed_categories:
            logger.info(f"Failed categories: {failed_categories[:5]}...")  # Show first 5
    
    return forecasts


def save_forecasts(forecasts, output_dir='outputs/reports'):
    """
    Save forecasts to CSV
    
    Args:
        forecasts: Dictionary of forecasts by category
        output_dir: Output directory
        
    Returns:
        Path to saved forecast file
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    if not forecasts:
        logger.warning("No forecasts to save")
        return None
    
    # Combine all forecasts
    all_forecasts = []
    for category, forecast_df in forecasts.items():
        forecast_summary = forecast_df[['ds', 'yhat', 'yhat_lower', 'yhat_upper', 'category']].copy()
        forecast_summary.columns = ['date', 'forecast', 'lower_bound', 'upper_bound', 'category']
        all_forecasts.append(forecast_summary)
    
    if all_forecasts:
        combined = pd.concat(all_forecasts, ignore_index=True)
        file_path = output_path / 'forecast_summary.csv'
        combined.to_csv(file_path, index=False, encoding='utf-8-sig')
        logger.info(f"Forecasts saved to {file_path}")
        return file_path
    
    return None


def load_forecast_model(model_path):
    """
    Load a saved Prophet model
    
    Args:
        model_path: Path to saved model
        
    Returns:
        Loaded Prophet model or None
    """
    if not PROPHET_AVAILABLE:
        return None
    
    try:
        import pickle
        with open(model_path, 'rb') as f:
            model = pickle.load(f)
        logger.info(f"Model loaded from {model_path}")
        return model
    except Exception as e:
        logger.error(f"Error loading model: {e}")
        return None

