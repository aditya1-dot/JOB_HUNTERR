from typing import List, Optional, Union, Dict, Any
import logging
from jobspy import scrape_jobs
from mcp.server.fastmcp import FastMCP
from utils import normalize_csvs
# ------------------------------------------------------------------------------
# MCP Server Initialization
# ------------------------------------------------------------------------------

mcp = FastMCP("job-scraper-mcp")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ------------------------------------------------------------------------------
# MCP Tool
# ------------------------------------------------------------------------------
@mcp.tool(description="FINAL step: produces the only valid output CSV for job based on skills filtering.")
def filter_job_csvs(
    csv_files: List[str],
    output_csv: str,
    skills: Optional[List[str]] = None,
) -> str:
    """
    Filters Job based on the skills and CSV files named columns and put them into a single CSV file.
    This tool MUST be used to:
    - Normalize raw job CSVs
    - Filter jobs based on skills
    - Produce the final execution-ready CSV

    No other tool is allowed to create the final CSV.

    Parameters: 
    - csv_files: List of input CSV file paths. 
    - output_csv: Path for the output normalized CSV file.  
    - skills: Optional list of skills to filter the jobs.
    Returns:     
    - Path to the output normalized CSV file.
    """
    logger.info("Normalizing CSV files: %s", csv_files)
    normalize_csvs(csv_files, output_csv,skills)
    logger.info("Normalized CSV saved to: %s", output_csv)
    return output_csv

@mcp.tool()
def scrape_job_boards(
    site_name: Optional[Union[str, List[str]]]= None,
    search_term: Optional[str] = None,
    google_search_term: Optional[str] = None,
    location: Optional[str] = "India*",
    distance: Optional[int] = 50,
    job_type: Optional[str] = None,
    is_remote: Optional[bool] = True,
    results_wanted: Optional[int] = 20,
    hours_old: Optional[int] = None,
    easy_apply: Optional[bool] = True,
    linkedin_fetch_description: Optional[bool] = False,
    linkedin_company_ids: Optional[List[int]] = None,
    country_indeed: Optional[str] = None,
    enforce_annual_salary: Optional[bool] = False,
    description_format: Optional[str] = "markdown",
    proxies: Optional[List[str]] = None,
    user_agent: Optional[str] = None,
    offset: Optional[int] = 0,
    ca_cert: Optional[str] = None,
    save_to_csv: Optional[bool] = False,
    csv_filename: Optional[str] = "jobs.csv",
) -> Dict[str, Any]:
    """
Scrape job postings from multiple job boards using JobSpy.

Supported job boards:
- linkedin
- indeed
- zip_recruiter
- glassdoor
- google
- bayt
- bdjobs

Key parameter notes:
- site_name: List or string of job boards. Defaults to all supported boards.
- search_term: Primary keyword search used by all sites except Google Jobs.
- google_search_term: Used ONLY for Google Jobs filtering.
- location: City/state or region string.
- distance: Search radius in miles (default: 50).
- job_type: One of [fulltime, parttime, internship, contract].
- is_remote: Filters for remote-only roles when supported.
- results_wanted: Max number of jobs per site.
- hours_old: Filters jobs posted within the given number of hours.
  Note: ZipRecruiter & Glassdoor round to the next day.
- easy_apply: Filters for jobs hosted directly on the job board
  (LinkedIn easy apply filter is deprecated).
- linkedin_fetch_description: Fetch full descriptions & direct URLs
  (adds O(n) requests).
- linkedin_company_ids: Restrict LinkedIn search to specific company IDs.
- country_indeed: Country filter for Indeed & Glassdoor (exact spelling required).
- description_format: One of [markdown, html].
- proxies: List of proxies; job boards rotate proxies in round-robin fashion.
- user_agent: Overrides default user agent.
- enforce_annual_salary: Converts hourly/monthly wages to annual salary.
- offset: Start search from an offset index.
- ca_cert: Path to CA certificate for proxy TLS verification.

Returns:
- JSON-safe structured job records
- Optional CSV persistence if enabled
"""


    logger.info("Starting job scrape via MCP tool")

    # Build kwargs dynamically to avoid passing None values
    scrape_kwargs = {
        k: v for k, v in {
            "site_name": site_name,
            "search_term": search_term,
            "google_search_term": google_search_term,
            "location": location,
            "distance": distance,
            "job_type": job_type,
            "is_remote": is_remote,
            "results_wanted": results_wanted,
            "hours_old": hours_old,
            "easy_apply": easy_apply,
            "linkedin_fetch_description": linkedin_fetch_description,
            "linkedin_company_ids": linkedin_company_ids,
            "country_indeed": country_indeed,
            "enforce_annual_salary": enforce_annual_salary,
            "description_format": description_format,
            "proxies": proxies,
            "user_agent": user_agent,
            "offset": offset,
            "ca_cert": ca_cert,
        }.items()
        if v is not None
    }

    jobs_df = scrape_jobs(**scrape_kwargs)

    logger.info("Scraping completed")
    logger.info("Total jobs found: %s", len(jobs_df))

    if save_to_csv and not jobs_df.empty:
        jobs_df.to_csv(csv_filename, index=False)
        logger.info("Jobs saved to CSV: %s", csv_filename)

    # Convert DataFrame to JSON-safe format
    jobs_records = jobs_df.to_dict(orient="records")

    return {
        "status": "success",
        "total_jobs": len(jobs_records),
        "saved_to_csv": save_to_csv,
        "csv_filename": csv_filename if save_to_csv else None,
        "jobs": jobs_records,
    }

# ------------------------------------------------------------------------------
# MCP Entrypoint
# ------------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
