# OCR Search Tool with AI Summarization

A powerful desktop application for searching through OCR-processed text files and generating AI-powered summaries of the results. Perfect for researchers, investigators, or anyone working with large collections of text documents.

## Features

- 🔍 **Flexible Search Modes**:
  - Full Context Search: Find keywords with surrounding context
  - File Names Only: Identify files containing keywords (fast search)
  - Full File Content: Include complete file contents in results

- 🤖 **AI-Powered Summarization**: 
  - Generate intelligent summaries of search results
  - Support for multiple AI models via OpenRouter
  - Streaming responses for real-time feedback
  - Automatic chunking for large datasets

- 📊 **User-Friendly Interface**:
  - Clean, resizable GUI with tabbed results
  - Real-time search progress and token counting
  - Debug mode for troubleshooting
  - Export functionality for results

- ⚙️ **Highly Configurable**:
  - Environment variable support
  - Customizable token limits and context windows
  - Multiple AI model options

## Quick Start

### Prerequisites

- Python 3.8 or higher
- OpenRouter API account (get your key at [openrouter.ai](https://openrouter.ai/keys))

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/epstein-search.git
   cd epstein-search
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure your environment**:
   ```bash
   # Copy the example environment file
   cp .env.example .env
   
   # Edit .env with your settings
   # At minimum, add your OpenRouter API key:
   # OPENROUTER_API_KEY=your_actual_api_key_here
   ```

4. **Run the application**:
   ```bash
   python app.py
   ```

## Configuration

### Environment Variables

All settings can be configured via environment variables in your `.env` file:

#### Required Settings
- `OPENROUTER_API_KEY`: Your OpenRouter API key

#### Optional Settings
- `MODEL_NAME`: AI model to use (default: `openai/gpt-4o-mini`)
- `MAX_MODEL_TOKENS`: Maximum tokens for the model (default: `128000`)
- `MAX_SUMMARY_OUTPUT`: Maximum tokens for AI output (default: `4000`)
- `CHUNK_TOKENS`: Tokens per chunk for large datasets (default: `120000`)
- `DEFAULT_SEARCH_PATH`: Default folder path for searches
- `DEFAULT_KEYWORDS`: Default search keywords
- `DEFAULT_CONTEXT_LINES`: Lines of context around matches (default: `10`)
- `WINDOW_WIDTH`: Application window width (default: `1200`)
- `WINDOW_HEIGHT`: Application window height (default: `800`)
- `ENABLE_DEBUG`: Enable debug mode (default: `True`)

### Supported AI Models

The tool supports any model available on OpenRouter. Popular options include:

- `openai/gpt-4o-mini` (default - fast and cost-effective)
- `openai/gpt-4o` (more capable, higher cost)
- `anthropic/claude-3-sonnet`
- `anthropic/claude-3-haiku`
- `google/gemini-pro`

## Usage Guide

### 1. Basic Search

1. **Select your folder**: Click "Browse" to choose a folder containing `.txt` files
2. **Enter keywords**: Type comma-separated keywords to search for
3. **Choose search mode**:
   - **Full Context Search**: Shows keyword matches with surrounding context
   - **File Names Only**: Lists files containing keywords (fastest option)
   - **Full File Content**: Includes complete file contents
4. **Click "🔍 Search Files"** to start the search

### 2. AI Summarization

After completing a search:

1. **Review search results** in the "Search Results" tab
2. **Click "🚀 Start AI Summary"** to generate an intelligent summary
3. **View the summary** in the "AI Summary" tab
4. **Enable Debug Mode** to see detailed API information

### 3. Export Results

- **Download Full Text**: Export all matching files' complete content to a formatted text file
- Choose your save location and format

### 4. Search Modes Explained

#### Full Context Search
Best for: Research and investigation
- Finds specific keyword occurrences
- Shows configurable lines of context before/after each match
- Ideal for understanding how keywords are used

#### File Names Only  
Best for: Quick discovery and large datasets
- Fastest search mode
- Simply lists files containing your keywords
- Perfect for initial filtering of large document collections

#### Full File Content
Best for: Comprehensive analysis
- Includes complete content of matching files
- Useful when you need full context
- Higher token usage for AI summarization

## Tips and Best Practices

### Search Optimization
- **Use specific keywords** for better results
- **Combine related terms** with commas (e.g., "person, name, contact")
- **Start with File Names Only** for large datasets to identify relevant files

### AI Summarization
- **Enable debug mode** to monitor token usage and API calls
- **Use gpt-4o-mini** for cost-effective summaries
- **Adjust context lines** based on your needs (more lines = more context but higher costs)

### Performance
- **Organize your text files** in logical folder structures
- **Use SSD storage** for faster file searching
- **Consider file size** when using Full File Content mode

## Troubleshooting

### Common Issues

**"No API key found" warning**:
- Ensure your `.env` file exists and contains `OPENROUTER_API_KEY=your_key`
- Verify your API key is valid at [openrouter.ai](https://openrouter.ai/keys)

**Search returns no results**:
- Check that your folder contains `.txt` files
- Verify keywords are spelled correctly
- Try broader or alternative search terms

**AI summarization fails**:
- Check your API key and account balance
- Ensure you have sufficient credits on OpenRouter
- Try a different model if the current one is unavailable

**Application crashes or freezes**:
- Enable debug mode to see detailed error messages
- Check that all required dependencies are installed
- Ensure you have sufficient RAM for large document sets

### Getting Help

1. **Enable Debug Mode** to see detailed execution information
2. **Check the console output** for error messages
3. **Review your `.env` configuration**
4. **Test with a small dataset** first

## Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.

## License

This project is open source. Please check the LICENSE file for details.

## Changelog

### Current Version
- Environment variable configuration
- Multiple AI model support
- Improved error handling
- Export functionality
- Debug mode enhancements

## Support

For support, please:
1. Check this README for common solutions
2. Search existing GitHub issues
3. Create a new issue with detailed information about your problem

---

**Note**: This tool is designed for legitimate research and document analysis purposes. Please ensure you have proper authorization to search and analyze any documents you process.
