# FPL Manager Assistant

A comprehensive Fantasy Premier League (FPL) management tool that helps users make data-driven decisions for their FPL teams.

## Features

- 📊 **Player Analysis**: Detailed player statistics and performance metrics
- 🏆 **Team Optimization**: AI-powered team selection and optimization
- 👑 **Captain Picks**: Data-driven captain recommendations
- 🔄 **Transfer Planning**: Smart transfer suggestions based on fixtures and form
- 📈 **Form Analysis**: Advanced player form and trend analysis
- 🎯 **Fixture Analysis**: Upcoming fixture difficulty analysis
- 🤖 **ML Predictions**: Machine learning-based point predictions
- 🔐 **FPL Integration**: Direct FPL account integration for personalized insights

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd fpl-manager-assistant
   ```

2. **Create and activate virtual environment:**
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # Unix/MacOS
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   Create a `.env` file in the root directory with:
   ```
   FPL_EMAIL=your_fpl_email
   FPL_PASSWORD=your_fpl_password
   ```

5. **Run the application:**
   ```bash
   streamlit run app/main.py
   ```

## Project Structure

```
fpl-manager-assistant/
├── app/                    # Streamlit application
├── src/                    # Core logic and analysis
├── data/                   # Data storage
├── tests/                  # Test suite
├── notebooks/             # Jupyter notebooks
├── assets/                # Static assets
└── deployment/            # Deployment configurations
```

## Development

1. **Code Style**
   - Follow PEP 8 guidelines
   - Use Black for code formatting
   - Run linting: `flake8 src/ app/`
   - Format code: `black src/ app/`

2. **Testing**
   ```bash
   pytest tests/
   ```

3. **Documentation**
   - Keep docstrings updated (Google style)
   - Update README for major changes
   - Document new features in appropriate places

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Fantasy Premier League API
- Streamlit for the web interface
- All contributors and users

## Support

For support, please open an issue in the repository or contact the maintainers.
