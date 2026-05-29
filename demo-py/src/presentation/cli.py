import sys
import argparse
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm

from src.application.use_cases import SearchToysUseCase
from src.application.dtos import ToySearchRequestDTO

console = Console()

class SearchConsoleApp:
    def __init__(self, search_use_case: SearchToysUseCase):
        self._search_use_case = search_use_case

    def run(self) -> None:
        parser = argparse.ArgumentParser(description="Composable Toy E-Commerce Search System")
        parser.add_argument("--search", type=str, help="Executes a single search query and exits")
        parser.add_argument("--limit", type=int, default=8, help="Number of results to return (default: 8)")
        parser.add_argument("--category", type=str, help="Filter results by category name")
        parser.add_argument("--price-max", type=float, help="Filter results by maximum price")
        args = parser.parse_args()

        if args.search:
            self._handle_single_search(args.search, args.limit, args.category, args.price_max)
            return

        self._launch_interactive_shell()

    def _handle_single_search(self, query: str, limit: int, category: Optional[str] = None, price_max: Optional[float] = None) -> None:
        request = ToySearchRequestDTO(
            query=query,
            limit=limit,
            category=category,
            price_max=price_max
        )
        try:
            response = self._search_use_case.execute(request)
            self._display_results(response)
        except Exception as e:
            console.print(f"[bold red]Search Error![/bold red] Failed to execute search: {e}")

    def _display_results(self, response) -> None:
        console.print()
        pipeline_log_table = Table(title="Search Pipeline Step Execution Log", show_header=True, header_style="bold blue")
        pipeline_log_table.add_column("Step", style="cyan")
        pipeline_log_table.add_column("Details", style="white")
        
        for log in response.pipeline_logs:
            if ":" in log:
                step_name, detail = log.split(":", 1)
                pipeline_log_table.add_row(step_name.strip(), detail.strip())
            else:
                pipeline_log_table.add_row("Pipeline Engine", log)
                
        console.print(pipeline_log_table)

        console.print()
        if not response.results:
            console.print(Panel("[bold red]No products matched your search query.[/bold red]\nTry adjusting your spelling or filters.", border_style="red", expand=False))
            return

        title_text = f"Search Results for '{response.corrected_query or response.query}' ({len(response.results)} matches)"
        results_table = Table(title=title_text, show_header=True, header_style="bold magenta", border_style="dim")
        
        results_table.add_column("Rank", justify="center", style="yellow")
        results_table.add_column("Product Name", style="bold white", width=35)
        results_table.add_column("Category", style="cyan")
        results_table.add_column("Price", justify="right", style="green")
        results_table.add_column("Age", justify="center", style="blue")
        results_table.add_column("Rating", justify="center", style="yellow")
        results_table.add_column("Keyword", justify="right", style="dim")
        results_table.add_column("Semantic", justify="right", style="dim")
        results_table.add_column("Score", justify="right", style="bold green")

        for r in response.results:
            results_table.add_row(
                str(r.rank),
                r.toy.name,
                r.toy.category,
                f"${r.toy.price:.2f}",
                r.toy.age_range,
                f"{r.toy.rating:.1f}",
                f"{r.keyword_score:.2f}",
                f"{r.semantic_score:.2f}",
                f"{r.final_score:.2f}"
            )

        console.print(results_table)
        console.print()

    def _launch_interactive_shell(self) -> None:
        console.clear()
        
        welcome_banner = """
========================================================================
WELCOME TO THE COMPOSABLE TOY SEARCH ENGINE (CLEAN & DDD)
========================================================================
Powered by: Clean Architecture, DDD, Repository, Unit of Work, DTO, DI
Features: Spellcheck, Hybrid Keyword FTS, Local TF-IDF Cosine Similarity,
          Context Boosting, and Composable Processing Pipeline.
========================================================================
        """
        console.print(Panel(welcome_banner, style="bold cyan"))
        
        try:
            products_count = 0
            with self._search_use_case._uow as uow:
                products_count = len(uow.toys.get_all())
                
            console.print(f"[green]Connection established to MySQL database 'toy_store'.[/green]")
            console.print(f"[green]Catalog contains [bold yellow]{products_count}[/bold yellow] products ready for searching.[/green]")
        except Exception as e:
            console.print(f"[bold red]Error: Could not connect to MySQL database.[/bold red]")
            console.print("Please verify that your MySQL server is running and database configuration in .env is correct.")
            console.print(f"\nConnection Error details: {e}")
            sys.exit(1)

        while True:
            console.print("[dim]Type 'exit' or 'quit' to close this application.[/dim]")
            query = Prompt.ask("\nEnter a toy name or search phrase")
            
            if query.lower() in ['exit', 'quit']:
                console.print("[bold yellow]Thank you for shopping at the Toy Store! Goodbye! [/bold yellow]")
                break
                
            if not query.strip():
                continue

            category = None
            price_max = None
            
            advanced = Confirm.ask("Apply search filters (category/price limits)?", default=False)
            if advanced:
                category = Prompt.ask("Filter by Category (leave blank for all)", default="")
                if not category.strip():
                    category = None
                    
                price_str = Prompt.ask("Filter by Maximum Price (leave blank for no limit)", default="")
                if price_str.strip():
                    try:
                        price_max = float(price_str)
                    except ValueError:
                        console.print("[red]Invalid price. Ignoring price filter.[/red]")

            self._handle_single_search(
                query=query, 
                limit=8, 
                category=category, 
                price_max=price_max
            )
