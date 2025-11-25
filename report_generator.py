def create_asin_report_html(data, asin_list):
    """
    Create a professional HTML email report for ASIN ranking data
    Using the exact HTML/CSS structure from app.py
    
    Args:
        data: List of dictionaries with ranking data
        asin_list: List of ASINs being tracked (target ASINs)
    
    Returns:
        HTML string for email body
    """
    # Group data by keyword and collect ASIN rankings
    report_data = []
    for row in data:
        keyword = row.get('keyword', 'N/A').replace('\u2033', '"').replace('\u2032', "'")
        
        # Collect all ASINs found in rankings for this keyword
        ranking_asins = set()
        for rank_col in ['sp_ad_1', 'sp_ad_2', 'organic_1', 'organic_2', 'organic_3']:
            asin_val = row.get(rank_col, '')
            if asin_val and asin_val != '---':
                ranking_asins.add(asin_val)
        
        # Determine missing target ASINs
        missing_asins = [asin for asin in asin_list if asin not in ranking_asins]
        missing_asins_str = ", ".join(missing_asins) if missing_asins else "All Ranking"
        
        report_data.append({
            "Keyword": keyword,
            "SP Ad Rank 1": row.get('sp_ad_1', '---') or '---',
            "SP Ad Rank 2": row.get('sp_ad_2', '---') or '---',
            "Organic Rank 1": row.get('organic_1', '---') or '---',
            "Organic Rank 2": row.get('organic_2', '---') or '---',
            "Organic Rank 3": row.get('organic_3', '---') or '---',
            "Missing ASINs": missing_asins_str
        })
    
    # Prepare table rows
    table_rows = [[row[col] for col in ["Keyword", "SP Ad Rank 1", "SP Ad Rank 2", 
                                         "Organic Rank 1", "Organic Rank 2", "Organic Rank 3", "Missing ASINs"]] 
                  for row in report_data]
    
    # Build HTML email body with professional CSS styling (exact copy from app.py)
    email_body = """
            <html>
            <head>
                <style>
                    body { font-family: Arial, sans-serif; }
                    h1 { color: #2c3e50; margin-bottom: 20px; }
                    .report-table {
                        border-collapse: collapse;
                        width: 100%;
                        margin-bottom: 20px;
                        box-shadow: 0 1px 3px rgba(0,0,0,0.2);
                    }
                    .report-table th {
                        background-color: #34495e;
                        color: white;
                        padding: 12px;
                        text-align: left;
                        font-weight: bold;
                    }
                    .report-table td {
                        padding: 10px;
                        border-bottom: 1px solid #ddd;
                    }
                    .report-table tr:nth-child(even) {
                        background-color: #f9f9f9;
                    }
                    .report-table tr:hover {
                        background-color: #f5f5f5;
                    }
                    .summary-box {
                        background-color: #f8f9fa;
                        border: 1px solid #dee2e6;
                        border-radius: 4px;
                        padding: 15px;
                        margin-top: 20px;
                    }
                    .stats-container {
                        display: grid;
                        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                        gap: 15px;
                        margin-top: 15px;
                    }
                    .stat-box {
                        background-color: white;
                        padding: 10px;
                        border-radius: 4px;
                        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                    }
                    .missing {
                        color: #e74c3c;
                    }
                    .ranking, .ranking .asin-link {
                        color: #27ae60;
                        text-decoration: none;
                    }
                    .competitor, .competitor .asin-link {
                        color: #e74c3c;
                        text-decoration: none;
                    }
                    .ranking .asin-link:hover,
                    .competitor .asin-link:hover {
                        text-decoration: underline;
                    }
                </style>
            </head>
            <body>
                <h1>ASIN Ranking Report</h1>
                <table class="report-table">
                    <thead>
                        <tr>
                            <th>Keywords</th>
                            <th>SP AD RANK 1</th>
                            <th>SP AD RANK 2</th>
                            <th>Organic Ranking 1</th>
                            <th>Organic Ranking 2</th>
                            <th>Organic Ranking 3</th>
                            <th>MISSING ASIN</th>
                        </tr>
                    </thead>
                    <tbody>
    """
    
    # Build table rows with ASIN links and color coding
    for row in table_rows:
        email_body += "<tr>"
        for idx, cell in enumerate(row):
            cell_content = cell
            if idx > 0:  # Skip keyword column
                if cell in ["No ASIN Ranking", "All ASINs Ranking", "---", "All Ranking"]:
                    cell_content = f'<span class="missing">{cell}</span>'
                else:
                    asins = cell.split(", ") if ", " in str(cell) else [cell]
                    asin_links = []
                    for asin in asins:
                        asin_clean = asin.strip()
                        if asin_clean and asin_clean not in ["No ASIN Ranking", "All ASINs Ranking", "---", "All Ranking"]:
                            # Color code ASINs: green for target, red for competitor
                            if asin_clean in asin_list:
                                amazon_url = f"https://www.amazon.in/dp/{asin_clean}"
                                asin_links.append(
                                    f'<span class="ranking" style="color: #27ae60;">'
                                    f'<a class="asin-link" href="{amazon_url}" target="_blank" style="color: inherit; text-decoration: none;">{asin_clean}</a>'
                                    f'</span>'
                                )
                            else:
                                amazon_url = f"https://www.amazon.in/dp/{asin_clean}"
                                asin_links.append(
                                    f'<span class="competitor" style="color: #e74c3c;">'
                                    f'<a class="asin-link" href="{amazon_url}" target="_blank" style="color: inherit; text-decoration: none;">{asin_clean}</a>'
                                    f'</span>'
                                )
                    cell_content = "<br>".join(asin_links) if asin_links else '<span class="missing">---</span>'
            email_body += f"<td>{cell_content}</td>"
        email_body += "</tr>"
    
    # Add summary section
    email_body += """
                    </tbody>
                </table>
                <div class="summary-box">
                    <h2>Summary</h2>
                    <div class="stats-container">
    """
    
    # Calculate statistics
    email_body += f"""
                        <div class="stat-box">
                            <strong>Total Keywords Analyzed:</strong><br>
                            {len(report_data)}
                        </div>
                        <div class="stat-box">
                            <strong>Target ASINs Tracked:</strong><br>
                            {len(asin_list)}
                        </div>
    """
    
    # Add position statistics
    for pos in ["SP Ad Rank 1", "SP Ad Rank 2", "Organic Rank 1", "Organic Rank 2", "Organic Rank 3"]:
        keywords_with_pos = sum(1 for row in report_data if row[pos] not in ["---", "No ASIN Ranking", "All Ranking"])
        email_body += f"""
                        <div class="stat-box">
                            <strong>Keywords with {pos}:</strong><br>
                            {keywords_with_pos}
                        </div>
        """
    
    # Close HTML
    email_body += """
                    </div>
                </div>
                <div class="summary-box" style="margin-top: 20px;">
                    <strong>Color Legend:</strong><br>
                    <span style="color: #27ae60; font-weight: bold;">GREEN = Target ASIN</span><br>
                    <span style="color: #e74c3c; font-weight: bold;">RED = Competitor ASIN</span>
                </div>
            </body>
            </html>
    """
    
    return email_body

