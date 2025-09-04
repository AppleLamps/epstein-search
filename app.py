import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import requests
import json
import threading
from tkinter.font import Font
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ===== CONFIGURATION SECTION =====
# These settings can be modified or set via environment variables

# API Configuration
API_KEY = os.getenv('OPENROUTER_API_KEY', '')
MODEL_NAME = os.getenv('MODEL_NAME', 'openai/gpt-4o-mini')  # Changed to more accessible model
API_BASE_URL = os.getenv('API_BASE_URL', 'https://openrouter.ai/api/v1/chat/completions')

# Model Token Limits
MAX_MODEL_TOKENS = int(os.getenv('MAX_MODEL_TOKENS', '128000'))  # Adjusted for gpt-4o-mini
MAX_SUMMARY_OUTPUT = int(os.getenv('MAX_SUMMARY_OUTPUT', '4000'))  # tokens for output from the model
CHUNK_TOKENS = int(os.getenv('CHUNK_TOKENS', '120000'))  # input tokens per chunk (to leave room for output)

# Search Configuration
DEFAULT_CONTEXT_LINES = int(os.getenv('DEFAULT_CONTEXT_LINES', '10'))  # lines before/after match
DEFAULT_SEARCH_PATH = os.getenv('DEFAULT_SEARCH_PATH', '')  # Default folder path
DEFAULT_KEYWORDS = os.getenv('DEFAULT_KEYWORDS', '')  # Default search keywords

# UI Configuration  
WINDOW_WIDTH = int(os.getenv('WINDOW_WIDTH', '1200'))
WINDOW_HEIGHT = int(os.getenv('WINDOW_HEIGHT', '800'))
ENABLE_DEBUG = os.getenv('ENABLE_DEBUG', 'True').lower() == 'true'

# Validation
if not API_KEY:
    print("WARNING: No API key found. Please set OPENROUTER_API_KEY environment variable or in .env file")

# ===== END CONFIGURATION SECTION =====

# ---- SIMPLE TOKEN ESTIMATOR ----
def estimate_tokens(text):
    # 1 token ≈ 4 chars (very rough!)
    return int(len(text) / 4)

# ---- OPENROUTER SUMMARIZATION FUNCTION ----
def openrouter_gpt4_1_summarize(text, api_key, debug_callback=None):
    if not api_key:
        error_msg = "[ERROR]: No API key provided. Please set your OPENROUTER_API_KEY."
        if debug_callback:
            debug_callback("🚨 DEBUG: Missing API key")
        return error_msg
    
    url = API_BASE_URL
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/your-username/epstein-search",  # Update with your GitHub repo
        "X-Title": "OCR Search Tool"
    }
    data = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "user", 
                "content": f"Analyze the following OCR contexts from text files and focus specifically on how the search keywords relate to and appear in these documents. For each mention of the keywords, explain:\n\n1. The context in which the keywords appear\n2. What relationships or connections are revealed\n3. Any patterns in how the keywords are used across different files\n4. Important findings related specifically to the searched keywords\n5. People, places, or events mentioned in connection with the keywords\n\nProvide a detailed analysis with bullet points focusing on keyword relevance:\n\n{text}"
            }
        ],
        "max_tokens": MAX_SUMMARY_OUTPUT,
        "stream": True  # Enable streaming
    }
    
    # DEBUG: Log request details
    if debug_callback:
        debug_callback(f"🔍 DEBUG: Making streaming API request to {url}")
        debug_callback(f"🔍 DEBUG: Model: {MODEL_NAME}")
        debug_callback(f"🔍 DEBUG: Input text length: {len(text)} chars ({estimate_tokens(text)} est. tokens)")
        debug_callback(f"🔍 DEBUG: Max output tokens: {MAX_SUMMARY_OUTPUT}")
    
    try:
        # Make streaming request
        with requests.post(url, headers=headers, data=json.dumps(data), stream=True, timeout=120) as response:
            
            # DEBUG: Log response details
            if debug_callback:
                debug_callback(f"🔍 DEBUG: Response status code: {response.status_code}")
            
            if not response.ok:
                error_msg = f"[ERROR]: {response.status_code} {response.text}"
                if debug_callback:
                    debug_callback(f"🚨 DEBUG: API request failed with status {response.status_code}")
                    debug_callback(f"🔍 DEBUG: Error response text: {response.text}")
                return error_msg
            
            if debug_callback:
                debug_callback("🔍 DEBUG: Starting stream processing...")
            
            # Process streaming response
            buffer = ""
            response_content = ""
            
            for chunk in response.iter_content(chunk_size=1024, decode_unicode=True):
                if chunk:
                    buffer += chunk
                    
                    # Process complete lines from buffer
                    while True:
                        line_end = buffer.find('\n')
                        if line_end == -1:
                            break
                        
                        line = buffer[:line_end].strip()
                        buffer = buffer[line_end + 1:]
                        
                        if line.startswith('data: '):
                            data = line[6:]
                            if data == '[DONE]':
                                break
                            
                            # Skip SSE comments
                            if data.startswith(': '):
                                continue
                            
                            try:
                                data_obj = json.loads(data)
                                if "choices" in data_obj and len(data_obj["choices"]) > 0:
                                    delta = data_obj["choices"][0].get("delta", {})
                                    content = delta.get("content", "")
                                    if content:
                                        response_content += content
                                        # Yield content for streaming display
                                        yield content
                            except json.JSONDecodeError:
                                # Ignore invalid JSON chunks
                                pass
            
            if debug_callback:
                debug_callback("🔍 DEBUG: Stream processing completed")
                debug_callback(f"🔍 DEBUG: Final response content length: {len(response_content)} chars")
            
            return response_content
            
    except requests.exceptions.Timeout:
        error_msg = "[ERROR]: Request timed out"
        if debug_callback:
            debug_callback("🚨 DEBUG: Request timed out after 2 minutes")
        return error_msg
    except requests.exceptions.RequestException as e:
        error_msg = f"[ERROR]: Request exception: {str(e)}"
        if debug_callback:
            debug_callback(f"🚨 DEBUG: Request exception: {str(e)}")
        return error_msg
    except Exception as e:
        error_msg = f"[ERROR]: Unexpected error: {str(e)}"
        if debug_callback:
            debug_callback(f"🚨 DEBUG: Unexpected error: {str(e)}")
        return error_msg

class OCRSearchApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Keyword OCR Search + AI Summarizer")
        self.root.geometry(f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}")
        
        # Variables
        self.folder_path = tk.StringVar(value=DEFAULT_SEARCH_PATH)
        self.keywords = tk.StringVar(value=DEFAULT_KEYWORDS)
        self.search_mode = tk.StringVar(value="Full Context Search")
        self.context_window = tk.IntVar(value=DEFAULT_CONTEXT_LINES)
        self.debug_mode = tk.BooleanVar(value=ENABLE_DEBUG)
        
        # Results storage
        self.results = []
        self.matched_files = set()
        
        self.setup_ui()
    
    def setup_ui(self):
        # Create main frame with paned window for resizable sections
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Left panel for controls
        left_frame = ttk.Frame(main_paned, width=350)
        main_paned.add(left_frame, weight=0)
        
        # Right panel for results
        right_frame = ttk.Frame(main_paned)
        main_paned.add(right_frame, weight=1)
        
        self.setup_controls(left_frame)
        self.setup_results_area(right_frame)
    
    def setup_controls(self, parent):
        # Title
        title_label = ttk.Label(parent, text="Search Settings", font=("Arial", 14, "bold"))
        title_label.pack(pady=(10, 20))
        
        # Folder selection
        ttk.Label(parent, text="Folder path:").pack(anchor=tk.W, padx=10)
        folder_frame = ttk.Frame(parent)
        folder_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        folder_entry = ttk.Entry(folder_frame, textvariable=self.folder_path, width=40)
        folder_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        browse_btn = ttk.Button(folder_frame, text="Browse", command=self.browse_folder)
        browse_btn.pack(side=tk.RIGHT, padx=(5, 0))
        
        # Keywords
        ttk.Label(parent, text="Keywords (comma-separated):").pack(anchor=tk.W, padx=10)
        keywords_entry = ttk.Entry(parent, textvariable=self.keywords, width=50)
        keywords_entry.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        # Search mode
        ttk.Label(parent, text="Search Mode:").pack(anchor=tk.W, padx=10)
        
        search_modes = [
            ("Full Context Search", "Full Context Search"),
            ("File Names Only", "File Names Only"),
            ("Full File Content", "Full File Content")
        ]
        
        for text, value in search_modes:
            ttk.Radiobutton(parent, text=text, variable=self.search_mode, 
                           value=value, command=self.on_search_mode_change).pack(anchor=tk.W, padx=20)
        
        # Context window (only for Full Context Search)
        self.context_frame = ttk.Frame(parent)
        self.context_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(self.context_frame, text="Context lines (before & after):").pack(anchor=tk.W)
        context_spinbox = ttk.Spinbox(self.context_frame, from_=1, to=20, 
                                     textvariable=self.context_window, width=10)
        context_spinbox.pack(anchor=tk.W)
        
        # Debug mode
        debug_check = ttk.Checkbutton(parent, text="Enable Debug Mode", variable=self.debug_mode)
        debug_check.pack(anchor=tk.W, padx=10, pady=10)
        
        # Search button
        search_btn = ttk.Button(parent, text="🔍 Search Files", command=self.start_search)
        search_btn.pack(fill=tk.X, padx=10, pady=20)
        
        # AI Summary button
        self.ai_btn = ttk.Button(parent, text="🚀 Start AI Summary", 
                                command=self.start_ai_summary, state=tk.DISABLED)
        self.ai_btn.pack(fill=tk.X, padx=10)
        
        # Download button
        self.download_btn = ttk.Button(parent, text="📄 Download Full Text", 
                                      command=self.download_full_text, state=tk.DISABLED)
        self.download_btn.pack(fill=tk.X, padx=10, pady=(5, 0))
        
        # Progress bar
        self.progress = ttk.Progressbar(parent, mode='indeterminate')
        self.progress.pack(fill=tk.X, padx=10, pady=10)
        
        # Status label
        self.status_label = ttk.Label(parent, text="Ready", font=("Arial", 9))
        self.status_label.pack(anchor=tk.W, padx=10)
        
        self.on_search_mode_change()  # Initialize UI state
    
    def setup_results_area(self, parent):
        # Notebook for tabbed results
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # Results tab
        self.results_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.results_frame, text="Search Results")
        
        # AI Summary tab
        self.ai_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.ai_frame, text="AI Summary")
        
        # Setup results display
        self.results_tree = ttk.Treeview(self.results_frame, columns=("File", "Line", "Context"), show="headings")
        self.results_tree.heading("File", text="File")
        self.results_tree.heading("Line", text="Line")
        self.results_tree.heading("Context", text="Context")
        
        self.results_tree.column("File", width=300)
        self.results_tree.column("Line", width=80)
        self.results_tree.column("Context", width=500)
        
        # Scrollbars for results
        results_scroll_y = ttk.Scrollbar(self.results_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        results_scroll_x = ttk.Scrollbar(self.results_frame, orient=tk.HORIZONTAL, command=self.results_tree.xview)
        self.results_tree.configure(yscrollcommand=results_scroll_y.set, xscrollcommand=results_scroll_x.set)
        
        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        results_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)
        results_scroll_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Setup AI summary display
        self.ai_text = scrolledtext.ScrolledText(self.ai_frame, wrap=tk.WORD, state=tk.DISABLED)
        self.ai_text.pack(fill=tk.BOTH, expand=True)
        
        # Setup debug display (hidden initially)
        self.debug_text = scrolledtext.ScrolledText(self.ai_frame, wrap=tk.WORD, state=tk.DISABLED, height=8)
    
    def browse_folder(self):
        folder = filedialog.askdirectory(initialdir=self.folder_path.get())
        if folder:
            self.folder_path.set(folder)
    
    def on_search_mode_change(self):
        # Show/hide context window based on search mode
        if self.search_mode.get() == "Full Context Search":
            self.context_frame.pack(fill=tk.X, padx=10, pady=10)
        else:
            self.context_frame.pack_forget()
    
    def update_status(self, message):
        self.status_label.config(text=message)
        self.root.update_idletasks()
    
    def debug_callback(self, message):
        if self.debug_mode.get():
            self.debug_text.config(state=tk.NORMAL)
            self.debug_text.insert(tk.END, message + "\n")
            self.debug_text.see(tk.END)
            self.debug_text.config(state=tk.DISABLED)
            self.root.update_idletasks()
    
    def start_search(self):
        # Clear previous results
        self.results.clear()
        self.matched_files.clear()
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        
        self.ai_btn.config(state=tk.DISABLED)
        self.download_btn.config(state=tk.DISABLED)
        
        # Start search in background thread
        search_thread = threading.Thread(target=self.perform_search)
        search_thread.daemon = True
        search_thread.start()
    
    def perform_search(self):
        try:
            self.root.after(0, lambda: self.progress.start())
            self.root.after(0, lambda: self.update_status("Searching..."))
            
            folder = self.folder_path.get()
            keywords_list = [k.strip().lower() for k in self.keywords.get().split(",") if k.strip()]
            mode = self.search_mode.get()
            
            if not os.path.exists(folder):
                self.root.after(0, lambda: messagebox.showerror("Error", "Folder does not exist!"))
                return
            
            if not keywords_list:
                self.root.after(0, lambda: messagebox.showerror("Error", "Please enter at least one keyword!"))
                return
            
            if mode == "File Names Only":
                self.search_file_names_only(folder, keywords_list)
            elif mode == "Full File Content":
                self.search_full_file_content(folder, keywords_list)
            else:  # Full Context Search
                self.search_full_context(folder, keywords_list)
            
            # Update UI in main thread
            self.root.after(0, self.search_completed)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Search failed: {str(e)}"))
        finally:
            self.root.after(0, lambda: self.progress.stop())
    
    def search_file_names_only(self, folder, keywords_list):
        count = 0
        for root, dirs, files in os.walk(folder):
            for filename in files:
                if filename.lower().endswith('.txt'):
                    file_path = os.path.join(root, filename)
                    try:
                        # Read file in chunks for faster processing
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            chunk_size = 8192
                            found_match = False
                            while True:
                                chunk = f.read(chunk_size).lower()
                                if not chunk:
                                    break
                                if any(k in chunk for k in keywords_list):
                                    self.matched_files.add(file_path)
                                    found_match = True
                                    break
                            if found_match:
                                count += 1
                                self.root.after(0, lambda c=count: self.update_status(f"Found {c} matching files..."))
                    except Exception as e:
                        print(f"Could not read {file_path}: {e}")
    
    def search_full_file_content(self, folder, keywords_list):
        total_tokens_so_far = 0
        file_count = 0
        skipped_files = 0
        
        for root, dirs, files in os.walk(folder):
            for filename in files:
                if filename.lower().endswith('.txt'):
                    file_path = os.path.join(root, filename)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            file_content = f.read()
                            
                        if any(k in file_content.lower() for k in keywords_list):
                            file_tokens = estimate_tokens(file_content)
                            
                            if total_tokens_so_far + file_tokens > (MAX_MODEL_TOKENS * 0.9):
                                skipped_files += 1
                                continue
                            
                            self.results.append({
                                "File": file_path,
                                "Line": "Full File",
                                "Context": file_content
                            })
                            total_tokens_so_far += file_tokens
                            file_count += 1
                            self.root.after(0, lambda fc=file_count, tt=total_tokens_so_far: 
                                          self.update_status(f"Loaded {fc} files (~{tt:,} tokens)"))
                    except Exception as e:
                        print(f"Could not read {file_path}: {e}")
    
    def search_full_context(self, folder, keywords_list):
        match_count = 0
        for root, dirs, files in os.walk(folder):
            for filename in files:
                if filename.lower().endswith('.txt'):
                    file_path = os.path.join(root, filename)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            lines = f.readlines()
                        
                        line_matches = []
                        for idx, line in enumerate(lines):
                            line_lower = line.lower()
                            if any(k in line_lower for k in keywords_list):
                                line_matches.append(idx)
                        
                        for idx in line_matches:
                            start = max(0, idx - self.context_window.get())
                            end = min(len(lines), idx + self.context_window.get() + 1)
                            context = "".join(lines[start:end])
                            self.results.append({
                                "File": file_path,
                                "Line": idx + 1,
                                "Context": context
                            })
                            match_count += 1
                            if match_count % 10 == 0:
                                self.root.after(0, lambda mc=match_count: self.update_status(f"Found {mc} matches..."))
                    except Exception as e:
                        print(f"Could not read {file_path}: {e}")
    
    def search_completed(self):
        mode = self.search_mode.get()
        
        if mode == "File Names Only":
            # Display matched files as a simple list
            for i, file_path in enumerate(sorted(self.matched_files)):
                rel_path = os.path.relpath(file_path, self.folder_path.get())
                self.results_tree.insert("", tk.END, values=(rel_path, "", ""))
            
            self.update_status(f"Found {len(self.matched_files)} matching files")
            
            # Enable download button for file names only mode
            if self.matched_files:
                self.download_btn.config(state=tk.NORMAL)
            
        else:
            # Display detailed results
            for result in self.results:
                rel_path = os.path.relpath(result["File"], self.folder_path.get())
                line = result["Line"]
                # Truncate context for display
                context = result["Context"][:100] + "..." if len(result["Context"]) > 100 else result["Context"]
                context = context.replace("\n", " ").replace("\r", "")
                
                self.results_tree.insert("", tk.END, values=(rel_path, line, context))
            
            total_tokens = sum(estimate_tokens(r["Context"]) for r in self.results)
            self.update_status(f"Found {len(self.results)} matches (~{total_tokens:,} tokens)")
            
            # Enable AI summary and download buttons if we have results
            if self.results and mode != "File Names Only":
                self.ai_btn.config(state=tk.NORMAL)
                self.download_btn.config(state=tk.NORMAL)
    
    def start_ai_summary(self):
        if not self.results:
            messagebox.showwarning("Warning", "No search results to summarize!")
            return
        
        self.ai_btn.config(state=tk.DISABLED)
        
        # Clear previous AI output
        self.ai_text.config(state=tk.NORMAL)
        self.ai_text.delete(1.0, tk.END)
        self.ai_text.config(state=tk.DISABLED)
        
        # Show debug area if debug mode is enabled
        if self.debug_mode.get():
            self.debug_text.pack(side=tk.BOTTOM, fill=tk.X, pady=(5, 0))
            self.debug_text.config(state=tk.NORMAL)
            self.debug_text.delete(1.0, tk.END)
            self.debug_text.config(state=tk.DISABLED)
        else:
            self.debug_text.pack_forget()
        
        # Switch to AI Summary tab
        self.notebook.select(self.ai_frame)
        
        # Start AI summarization in background thread
        ai_thread = threading.Thread(target=self.perform_ai_summary)
        ai_thread.daemon = True
        ai_thread.start()
    
    def perform_ai_summary(self):
        try:
            self.root.after(0, lambda: self.progress.start())
            self.root.after(0, lambda: self.update_status("Generating AI summary..."))
            
            # Prepare context based on search mode
            if self.search_mode.get() == "Full File Content":
                all_contexts = "\n\n".join([f"[{os.path.relpath(r['File'], self.folder_path.get())}]:\n{r['Context']}" for r in self.results])
            else:
                all_contexts = "\n\n".join([f"[{os.path.relpath(r['File'], self.folder_path.get())} L{r['Line']}]: {r['Context']}" for r in self.results])
            
            total_tokens = estimate_tokens(all_contexts)
            
            debug_callback = self.debug_callback if self.debug_mode.get() else None
            
            # Handle chunking if needed
            if total_tokens > CHUNK_TOKENS:
                self.process_chunks(all_contexts, debug_callback)
            else:
                self.process_single_request(all_contexts, debug_callback)
            
        except Exception as e:
            error_msg = f"AI Summary failed: {str(e)}"
            self.root.after(0, lambda: messagebox.showerror("Error", error_msg))
        finally:
            self.root.after(0, lambda: self.progress.stop())
            self.root.after(0, lambda: self.ai_btn.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.update_status("AI summary completed"))
    
    def process_single_request(self, all_contexts, debug_callback):
        summary_generator = openrouter_gpt4_1_summarize(all_contexts, API_KEY, debug_callback)
        
        if hasattr(summary_generator, '__iter__'):
            # Handle streaming response
            for content_chunk in summary_generator:
                self.root.after(0, lambda chunk=content_chunk: self.append_ai_text(chunk))
        else:
            # Handle non-streaming response
            self.root.after(0, lambda: self.append_ai_text(str(summary_generator)))
    
    def process_chunks(self, all_contexts, debug_callback):
        # Split into chunks (simplified for this example)
        chunks = []
        current_chunk = ""
        chunk_tokens = 0
        
        for result in self.results:
            if self.search_mode.get() == "Full File Content":
                ctx = f"[{os.path.relpath(result['File'], self.folder_path.get())}]:\n{result['Context']}\n\n"
            else:
                ctx = f"[{os.path.relpath(result['File'], self.folder_path.get())} L{result['Line']}]: {result['Context']}\n"
            
            ctx_tokens = estimate_tokens(ctx)
            if chunk_tokens + ctx_tokens > CHUNK_TOKENS:
                chunks.append(current_chunk)
                current_chunk = ""
                chunk_tokens = 0
            current_chunk += ctx
            chunk_tokens += ctx_tokens
        
        if current_chunk:
            chunks.append(current_chunk)
        
        # Process each chunk
        for i, chunk in enumerate(chunks):
            self.root.after(0, lambda i=i, total=len(chunks): self.append_ai_text(f"\n--- Chunk {i+1} of {total} ---\n"))
            
            summary_generator = openrouter_gpt4_1_summarize(chunk, API_KEY, debug_callback)
            
            if hasattr(summary_generator, '__iter__'):
                for content_chunk in summary_generator:
                    self.root.after(0, lambda chunk=content_chunk: self.append_ai_text(chunk))
            else:
                self.root.after(0, lambda: self.append_ai_text(str(summary_generator)))
            
            self.root.after(0, lambda: self.append_ai_text("\n\n"))
    
    def append_ai_text(self, text):
        self.ai_text.config(state=tk.NORMAL)
        self.ai_text.insert(tk.END, text)
        self.ai_text.see(tk.END)
        self.ai_text.config(state=tk.DISABLED)
        self.root.update_idletasks()
    
    def download_full_text(self):
        """Download all matching files' full content to a single formatted TXT file"""
        mode = self.search_mode.get()
        
        # Prepare the data based on search mode
        if mode == "File Names Only":
            if not self.matched_files:
                messagebox.showwarning("Warning", "No files found to download!")
                return
            files_to_process = list(self.matched_files)
        else:
            if not self.results:
                messagebox.showwarning("Warning", "No search results to download!")
                return
            # Extract unique files from results
            files_to_process = list(set([r["File"] for r in self.results]))
        
        # Ask user where to save the file
        save_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            title="Save Full Text Export"
        )
        
        if not save_path:
            return  # User cancelled
        
        try:
            self.progress.start()
            self.update_status("Preparing download...")
            
            # Generate the content
            content_lines = []
            content_lines.append("=" * 80)
            content_lines.append("FULL TEXT EXPORT - OCR SEARCH RESULTS")
            content_lines.append("=" * 80)
            content_lines.append(f"Generated on: {self.get_current_timestamp()}")
            content_lines.append(f"Search folder: {self.folder_path.get()}")
            content_lines.append(f"Keywords: {self.keywords.get()}")
            content_lines.append(f"Search mode: {mode}")
            content_lines.append(f"Total files: {len(files_to_process)}")
            content_lines.append("=" * 80)
            content_lines.append("")
            
            # Process each file
            for i, file_path in enumerate(sorted(files_to_process)):
                try:
                    # Update status
                    self.update_status(f"Processing file {i+1} of {len(files_to_process)}...")
                    
                    # Read the full file content
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        file_content = f.read()
                    
                    # Add file header
                    rel_path = os.path.relpath(file_path, self.folder_path.get())
                    content_lines.append("-" * 80)
                    content_lines.append(f"FILE {i+1}: {rel_path}")
                    content_lines.append(f"Full path: {file_path}")
                    content_lines.append(f"File size: {len(file_content):,} characters")
                    content_lines.append("-" * 80)
                    content_lines.append("")
                    
                    # Add the file content
                    content_lines.append(file_content)
                    content_lines.append("")
                    content_lines.append("=" * 40 + " END OF FILE " + "=" * 40)
                    content_lines.append("")
                    content_lines.append("")
                    
                except Exception as e:
                    content_lines.append(f"ERROR reading file {rel_path}: {str(e)}")
                    content_lines.append("")
            
            # Add footer
            content_lines.append("=" * 80)
            content_lines.append("END OF EXPORT")
            content_lines.append(f"Total files processed: {len(files_to_process)}")
            content_lines.append("=" * 80)
            
            # Write to file
            self.update_status("Writing export file...")
            with open(save_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(content_lines))
            
            self.progress.stop()
            self.update_status("Export completed successfully!")
            
            # Show success message with file info
            file_size = os.path.getsize(save_path)
            messagebox.showinfo(
                "Export Complete", 
                f"Successfully exported {len(files_to_process)} files to:\n\n{save_path}\n\nFile size: {file_size:,} bytes"
            )
            
        except Exception as e:
            self.progress.stop()
            self.update_status("Export failed!")
            messagebox.showerror("Error", f"Failed to create export file:\n\n{str(e)}")
    
    def get_current_timestamp(self):
        """Get current timestamp for the export header"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def main():
    root = tk.Tk()
    app = OCRSearchApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
