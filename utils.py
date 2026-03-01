import json
import os
import csv
import io
from datetime import datetime
from typing import Dict, List, Any
import pandas as pd

# WeasyPrint availability flag
WEASYPRINT_AVAILABLE = False

def check_weasyprint_available():
    """Check if WeasyPrint is available and set the flag."""
    global WEASYPRINT_AVAILABLE
    try:
        from weasyprint import HTML, CSS
        from weasyprint.text.fonts import FontConfiguration
        WEASYPRINT_AVAILABLE = True
        return True
    except ImportError:
        WEASYPRINT_AVAILABLE = False
        print("Warning: WeasyPrint not available. PDF export will be disabled.")
        return False

def save_project_to_file(project_name: str, project_data: Dict[str, Any]) -> bool:
    """Save project data to a JSON file."""
    try:
        filename = f"storage/{project_name}.json"
        os.makedirs('storage', exist_ok=True)
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(project_data, f, indent=2, ensure_ascii=False)
        
        return True
    except Exception as e:
        print(f"Error saving project: {e}")
        return False

def load_project_from_file(project_name: str) -> Dict[str, Any]:
    """Load project data from a JSON file."""
    try:
        filename = f"storage/{project_name}.json"
        
        if not os.path.exists(filename):
            return None
        
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    except Exception as e:
        print(f"Error loading project: {e}")
        return None

def generate_csv(project_data: Dict[str, Any]) -> str:
    """Generate CSV content from project schedule."""
    try:
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['Week Start', 'Week Number', 'Task Title', 'Milestone', 'Hours Assigned'])
        
        # Write schedule data
        schedule = project_data.get('schedule', [])
        for week in schedule:
            week_start = week.get('week_start', '')
            week_number = week.get('week_number', '')
            
            for task in week.get('tasks', []):
                writer.writerow([
                    week_start,
                    week_number,
                    task.get('task_title', ''),
                    task.get('milestone', ''),
                    task.get('hours_assigned', 0)
                ])
        
        return output.getvalue()
    
    except Exception as e:
        print(f"Error generating CSV: {e}")
        return ""

def generate_ics(project_data: Dict[str, Any]) -> str:
    """Generate an ICS calendar file from project data."""
    try:
        tasks = project_data.get('tasks', [])
        schedule = project_data.get('schedule', [])
        
        ics_content = [
            "BEGIN:VCALENDAR",
            "VERSION:2.0",
            "PRODID:-//Plannerium//Project Plan//EN",
            "CALSCALE:GREGORIAN",
            "METHOD:PUBLISH"
        ]
        
        current_date = datetime.now()
        if 'start_date' in project_data:
            try:
                current_date = datetime.fromisoformat(project_data['start_date'])
            except:
                pass

        # Create a mapping of task_id to task details
        task_map = {t['id']: t for t in tasks}
        
        from datetime import timedelta
        
        for week in schedule:
            week_start_str = week.get('week_start')
            if week_start_str:
                try:
                    week_start = datetime.fromisoformat(week_start_str)
                except:
                    week_start = current_date
            else:
                week_start = current_date
                
            # Distribute tasks across the week (Mon-Fri)
            week_tasks = week.get('tasks', [])
            if not week_tasks:
                continue
                
            days_offset = 0
            for task_ref in week_tasks:
                task_id = task_ref.get('task_id')
                task = task_map.get(task_id)
                
                if not task:
                    continue
                    
                # Simple scheduling: 1 task per day or spread out
                task_date = week_start + timedelta(days=days_offset)
                if task_date.weekday() > 4: # Skip weekends if possible
                    task_date = week_start + timedelta(days=0) 
                
                # Format date for ICS (YYYYMMDD)
                dt_start = task_date.strftime('%Y%m%d')
                dt_end = (task_date + timedelta(days=1)).strftime('%Y%m%d') # All day event
                
                now_str = datetime.now().strftime('%Y%m%dT%H%M%SZ')
                
                # Clean description
                desc = task.get('description', '').replace('\n', '\\n').replace(',', '\\,')
                
                ics_content.extend([
                    "BEGIN:VEVENT",
                    f"DTSTAMP:{now_str}",
                    f"UID:{task_id}@{project_data.get('project_name', 'plannerium').replace(' ', '_')}",
                    f"DTSTART;VALUE=DATE:{dt_start}",
                    f"DTEND;VALUE=DATE:{dt_end}",
                    f"SUMMARY:{task.get('title', 'Task')}",
                    f"DESCRIPTION:{desc} (Est: {task.get('estimated_hours', 0)}h)",
                    "STATUS:CONFIRMED",
                    "END:VEVENT"
                ])
                
                days_offset = (days_offset + 1) % 5

        ics_content.append("END:VCALENDAR")
        
        return "\r\n".join(ics_content)
    except Exception as e:
        print(f"Error generating ICS: {e}")
        return ""

def generate_pdf(project_data: Dict[str, Any]) -> bytes:
    """Generate PDF content from project data."""
    try:
        # Check if WeasyPrint is available and working
        if not check_weasyprint_available():
            print("PDF generation disabled - WeasyPrint not available")
            return b""
        
        try:
            # Import WeasyPrint only when needed
            from weasyprint import HTML, CSS
            from weasyprint.text.fonts import FontConfiguration
            
            # Create comprehensive HTML content for PDF
            html_content = create_comprehensive_pdf_html(project_data)
            
            # Configure fonts
            font_config = FontConfiguration()
            
            # Generate PDF
            pdf_bytes = HTML(string=html_content).write_pdf(
                font_config=font_config
            )
            
            return pdf_bytes
        
        except Exception as weasyprint_error:
            print(f"WeasyPrint error: {weasyprint_error}")
            print("Falling back to simple PDF generation")
            # Fall back to simpler HTML to PDF conversion
            try:
                from weasyprint import HTML
                html_content = create_pdf_html(project_data)
                pdf_bytes = HTML(string=html_content).write_pdf()
                return pdf_bytes
            except Exception as fallback_error:
                print(f"Fallback PDF generation failed: {fallback_error}")
                return b""
    
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return b""

def create_pdf_html(project_data: Dict[str, Any]) -> str:
    """Create HTML content for PDF generation."""
    project_name = project_data.get('project_name', 'Project Plan')
    goal = project_data.get('goal', 'No goal specified')
    start_date = project_data.get('start_date', '')
    deadline = project_data.get('deadline', '')
    hours_per_week = project_data.get('hours_per_week', 0)
    
    tasks = project_data.get('tasks', [])
    schedule = project_data.get('schedule', [])
    risks = project_data.get('risks', [])
    optimizations = project_data.get('optimizations', [])
    
    # Generate task table
    task_rows_list = []
    for task in tasks:
        priority_color = {
            'High': '#dc3545',
            'Medium': '#ffc107', 
            'Low': '#28a745'
        }.get(task.get('priority_label', 'Medium'), '#6c757d')
        
        task_rows_list.append(f"""
        <tr>
            <td>{task.get('title', '')}</td>
            <td>{task.get('milestone', '')}</td>
            <td>{task.get('estimated_hours', 0)}</td>
            <td><span style="color: {priority_color}; font-weight: bold;">{task.get('priority_label', '')}</span></td>
            <td>{', '.join(task.get('dependencies', []))}</td>
        </tr>
        """)
    task_rows = "".join(task_rows_list)
    
    # Generate schedule table
    schedule_rows_list = []
    for week in schedule:
        for task in week.get('tasks', []):
            schedule_rows_list.append(f"""
            <tr>
                <td>{week.get('week_start', '')}</td>
                <td>Week {week.get('week_number', '')}</td>
                <td>{task.get('task_title', '')}</td>
                <td>{task.get('milestone', '')}</td>
                <td>{task.get('hours_assigned', 0)}</td>
            </tr>
            """)
    schedule_rows = "".join(schedule_rows_list)
    
    # Generate risk table
    risk_rows_list = []
    for risk in risks:
        severity_color = {
            'High': '#dc3545',
            'Medium': '#ffc107',
            'Low': '#28a745'
        }.get(risk.get('severity', 'Medium'), '#6c757d')
        
        risk_rows_list.append(f"""
        <tr>
            <td>{risk.get('description', '')}</td>
            <td>{risk.get('probability', '')}</td>
            <td>{risk.get('impact', '')}</td>
            <td><span style="color: {severity_color}; font-weight: bold;">{risk.get('severity', '')}</span></td>
            <td>{risk.get('mitigation', '')}</td>
        </tr>
        """)
    risk_rows = "".join(risk_rows_list)
    
    # Generate optimization list
    optimization_items_list = []
    for opt in optimizations:
        optimization_items_list.append(f"""
        <div style="margin-bottom: 15px; padding: 10px; background-color: #f8f9fa; border-left: 4px solid #007bff;">
            <strong>{opt.get('title', '')}</strong> ({opt.get('category', '')})
            <br>
            {opt.get('description', '')}
            <br>
            <em>Impact: {opt.get('impact', '')}</em>
        </div>
        """)
    optimization_items = "".join(optimization_items_list)
    
    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{project_name} - Project Plan</title>
        <style>
            body {{
                font-family: 'Arial', sans-serif;
                line-height: 1.6;
                color: #333;
                margin: 0;
                padding: 20px;
            }}
            .header {{
                text-align: center;
                margin-bottom: 30px;
                padding-bottom: 20px;
                border-bottom: 2px solid #007bff;
            }}
            .header h1 {{
                color: #007bff;
                margin: 0;
            }}
            .project-info {{
                background-color: #f8f9fa;
                padding: 15px;
                border-radius: 5px;
                margin-bottom: 30px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 30px;
                font-size: 12px;
            }}
            th, td {{
                border: 1px solid #ddd;
                padding: 8px;
                text-align: left;
            }}
            th {{
                background-color: #007bff;
                color: white;
                font-weight: bold;
            }}
            tr:nth-child(even) {{
                background-color: #f9f9f9;
            }}
            .section {{
                margin-bottom: 40px;
            }}
            .section h2 {{
                color: #007bff;
                border-bottom: 1px solid #ddd;
                padding-bottom: 10px;
            }}
            .footer {{
                text-align: center;
                margin-top: 50px;
                padding-top: 20px;
                border-top: 1px solid #ddd;
                font-size: 12px;
                color: #666;
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>{project_name}</h1>
            <p>Comprehensive Project Plan</p>
        </div>
        
        <div class="project-info">
            <h3>Project Overview</h3>
            <p><strong>Goal:</strong> {goal}</p>
            <p><strong>Start Date:</strong> {start_date}</p>
            <p><strong>Deadline:</strong> {deadline}</p>
            <p><strong>Hours per Week:</strong> {hours_per_week}</p>
            <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M')}</p>
        </div>
        
        <div class="section">
            <h2>Tasks & Milestones</h2>
            <table>
                <thead>
                    <tr>
                        <th>Task</th>
                        <th>Milestone</th>
                        <th>Estimated Hours</th>
                        <th>Priority</th>
                        <th>Dependencies</th>
                    </tr>
                </thead>
                <tbody>
                    {task_rows}
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>Weekly Schedule</h2>
            <table>
                <thead>
                    <tr>
                        <th>Week Start</th>
                        <th>Week</th>
                        <th>Task</th>
                        <th>Milestone</th>
                        <th>Hours Assigned</th>
                    </tr>
                </thead>
                <tbody>
                    {schedule_rows}
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>Risk Analysis</h2>
            <table>
                <thead>
                    <tr>
                        <th>Risk Description</th>
                        <th>Probability</th>
                        <th>Impact</th>
                        <th>Severity</th>
                        <th>Mitigation Strategy</th>
                    </tr>
                </thead>
                <tbody>
                    {risk_rows}
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>Optimization Suggestions</h2>
            {optimization_items}
        </div>
        
        <div class="footer">
            <p>Generated by Plannerium - Intelligent Multi-Agent Planning System</p>
        </div>
    </body>
    </html>
    """
    
    return html_template

def create_comprehensive_pdf_html(project_data: Dict[str, Any]) -> str:
    """Create comprehensive HTML content for PDF generation with time tracking and all components."""
    project_name = project_data.get('project_name', 'Project Plan')
    goal = project_data.get('goal', 'No goal specified')
    start_date = project_data.get('start_date', '')
    deadline = project_data.get('deadline', '')
    hours_per_week = project_data.get('hours_per_week', 0)
    
    tasks = project_data.get('tasks', [])
    schedule = project_data.get('schedule', [])
    risks = project_data.get('risks', [])
    optimizations = project_data.get('optimizations', [])
    time_tracking = project_data.get('time_tracking', {})
    performance_metrics = project_data.get('performance_metrics', {})
    
    # Calculate time statistics
    time_stats = calculate_time_statistics(project_data)
    
    # Generate comprehensive task table
    task_rows_list = []
    for task in tasks:
        priority_color = {
            'High': '#dc3545',
            'Medium': '#ffc107',
            'Low': '#28a745'
        }.get(task.get('priority_label', 'Medium'), '#6c757d')
        
        timer_data = time_tracking.get('taskTimers', {}).get(task.get('id', ''), {})
        actual_time = time_tracking.get('actualTimes', {}).get(task.get('id', ''), {})
        
        task_status = "Not Started"
        if timer_data.get('completed'):
            task_status = "Completed"
        elif timer_data.get('startTime'):
            task_status = "In Progress"
        
        task_rows_list.append(f"""
        <tr>
            <td>{task.get('title', '')}</td>
            <td>{task.get('milestone', '')}</td>
            <td>{task.get('estimated_hours', 0)}</td>
            <td>{f"{actual_time.get('actual', 0):.1f}" if actual_time else '0.0'}</td>
            <td>{f"{actual_time.get('variance', 0):.1f}" if actual_time else '0.0'}</td>
            <td><span style="color: {priority_color}; font-weight: bold;">{task.get('priority_label', '')}</span></td>
            <td>{task_status}</td>
            <td>{', '.join(task.get('dependencies', []))}</td>
        </tr>
        """)
    task_rows = "".join(task_rows_list)
    
    # Generate enhanced schedule table
    schedule_rows_list = []
    for week in schedule:
        for task in week.get('tasks', []):
            schedule_rows_list.append(f"""
            <tr>
                <td>{week.get('week_start', '')}</td>
                <td>Week {week.get('week_number', '')}</td>
                <td>{task.get('task_title', '')}</td>
                <td>{task.get('milestone', '')}</td>
                <td>{task.get('hours_assigned', 0)}</td>
            </tr>
            """)
    schedule_rows = "".join(schedule_rows_list)
    
    # Generate time tracking summary
    time_tracking_summary = ""
    if time_stats:
        time_tracking_summary = f"""
        <div class="time-summary-section">
            <h3>Time Tracking Summary</h3>
            <div class="time-stats-grid">
                <div class="time-stat-card">
                    <h4>Project Duration</h4>
                    <p><strong>Start:</strong> {start_date}</p>
                    <p><strong>Deadline:</strong> {deadline}</p>
                    <p><strong>Time Remaining:</strong> {time_stats.get('time_left', 'N/A')}</p>
                </div>
                <div class="time-stat-card">
                    <h4>Time Analysis</h4>
                    <p><strong>Total Estimated:</strong> {time_stats.get('total_estimated', 0):.1f} hours</p>
                    <p><strong>Total Actual:</strong> {time_stats.get('total_actual', 0):.1f} hours</p>
                    <p><strong>Variance:</strong> <span style="color: {'#dc3545' if time_stats.get('variance', 0) > 0 else '#28a745'}; font-weight: bold;">{time_stats.get('variance', 0):+.1f} hours</span></p>
                </div>
                <div class="time-stat-card">
                    <h4>Progress Metrics</h4>
                    <p><strong>Tasks Completed:</strong> {time_stats.get('completed_tasks', 0)} / {time_stats.get('total_tasks', 0)}</p>
                    <p><strong>Project Progress:</strong> {time_stats.get('progress_percentage', 0):.1f}%</p>
                    <p><strong>On Track:</strong> {'Yes' if time_stats.get('on_track', True) else 'No'}</p>
                </div>
            </div>
        </div>
        """
    
    # Generate performance metrics section
    performance_section = ""
    if performance_metrics:
        agent_times = performance_metrics.get('agent_times', {})
        performance_section = f"""
        <div class="performance-section">
            <h3>AI Performance Metrics</h3>
            <table class="performance-table">
                <thead>
                    <tr>
                        <th>Metric</th>
                        <th>Value</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>Total Planning Time</td>
                        <td>{performance_metrics.get('total_time', 0):.2f} seconds</td>
                    </tr>
                    <tr>
                        <td>Tasks Generated</td>
                        <td>{performance_metrics.get('total_tasks', 0)}</td>
                    </tr>
                    <tr>
                        <td>Schedule Weeks</td>
                        <td>{performance_metrics.get('total_schedule_weeks', 0)}</td>
                    </tr>
                    <tr>
                        <td>Risks Identified</td>
                        <td>{performance_metrics.get('total_risks', 0)}</td>
                    </tr>
                    <tr>
                        <td>Optimizations Suggested</td>
                        <td>{performance_metrics.get('total_optimizations', 0)}</td>
                    </tr>
                </tbody>
            </table>
            
            <h4>Agent Performance Times</h4>
            <table class="agent-performance-table">
                <thead>
                    <tr>
                        <th>Agent</th>
                        <th>Processing Time (seconds)</th>
                    </tr>
                </thead>
                <tbody>
                    <tr><td>Decomposition Agent</td><td>{agent_times.get('decomposition', 0):.2f}</td></tr>
                    <tr><td>Prioritization Agent</td><td>{agent_times.get('prioritization', 0):.2f}</td></tr>
                    <tr><td>Scheduling Agent</td><td>{agent_times.get('scheduling', 0):.2f}</td></tr>
                    <tr><td>Risk Analysis Agent</td><td>{agent_times.get('risk_analysis', 0):.2f}</td></tr>
                    <tr><td>Optimization Agent</td><td>{agent_times.get('optimization', 0):.2f}</td></tr>
                </tbody>
            </table>
        </div>
        """
    
    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <title>{project_name} - Comprehensive Project Plan</title>
        <style>
            body {{
                font-family: 'Arial', sans-serif;
                line-height: 1.6;
                color: #333;
                margin: 0;
                padding: 20px;
                background: #f8f9fa;
            }}
            .header {{
                text-align: center;
                margin-bottom: 30px;
                padding: 30px;
                background: linear-gradient(135deg, #007bff, #0056b3);
                color: white;
                border-radius: 10px;
                box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
            }}
            .header h1 {{
                margin: 0;
                font-size: 28px;
                font-weight: 700;
            }}
            .header p {{
                margin: 10px 0 0 0;
                font-size: 16px;
                opacity: 0.9;
            }}
            .section {{
                background: white;
                margin-bottom: 30px;
                padding: 25px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
                page-break-inside: avoid;
            }}
            .section h2 {{
                color: #007bff;
                border-bottom: 3px solid #007bff;
                padding-bottom: 10px;
                margin-bottom: 20px;
                font-size: 22px;
                font-weight: 700;
            }}
            .section h3 {{
                color: #495057;
                margin: 20px 0 15px 0;
                font-size: 18px;
                font-weight: 600;
            }}
            .project-info {{
                background: linear-gradient(135deg, #e3f2fd, #bbdefb);
                padding: 20px;
                border-radius: 10px;
                margin-bottom: 30px;
                border-left: 5px solid #007bff;
            }}
            .project-info h3 {{
                margin-top: 0;
                color: #1565c0;
            }}
            .project-info p {{
                margin: 8px 0;
                font-size: 14px;
            }}
            .project-info strong {{
                color: #0d47a1;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
                margin-bottom: 20px;
                font-size: 13px;
                background: white;
                border-radius: 8px;
                overflow: hidden;
                box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
            }}
            th {{
                background: linear-gradient(135deg, #007bff, #0056b3);
                color: white;
                font-weight: 600;
                padding: 12px 8px;
                text-align: left;
                font-size: 12px;
            }}
            td {{
                padding: 10px 8px;
                border-bottom: 1px solid #e9ecef;
                vertical-align: top;
            }}
            tr:nth-child(even) {{
                background-color: #f8f9fa;
            }}
            tr:hover {{
                background-color: #e3f2fd;
            }}
            .time-summary-section {{
                background: linear-gradient(135deg, #e8f5e8, #c8e6c9);
                border-left: 5px solid #28a745;
                padding: 20px;
                border-radius: 10px;
                margin-bottom: 30px;
            }}
            .time-stats-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                gap: 15px;
                margin-top: 15px;
            }}
            .time-stat-card {{
                background: white;
                padding: 15px;
                border-radius: 8px;
                border: 1px solid #dee2e6;
                box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
            }}
            .time-stat-card h4 {{
                margin: 0 0 10px 0;
                color: #155724;
                font-size: 14px;
                font-weight: 600;
            }}
            .time-stat-card p {{
                margin: 5px 0;
                font-size: 13px;
                color: #495057;
            }}
            .performance-section {{
                background: linear-gradient(135deg, #fff3cd, #ffeaa7);
                border-left: 5px solid #ffc107;
                padding: 20px;
                border-radius: 10px;
                margin-bottom: 30px;
            }}
            .performance-table, .agent-performance-table {{
                margin: 15px 0;
                background: white;
            }}
            .performance-table th, .agent-performance-table th {{
                background: linear-gradient(135deg, #ffc107, #e0a800);
                color: #212529;
            }}
            .optimization-item {{
                background: linear-gradient(135deg, #f8f9fa, #e9ecef);
                margin-bottom: 15px;
                padding: 15px;
                border-radius: 8px;
                border-left: 4px solid #17a2b8;
                box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
            }}
            .optimization-item h5 {{
                color: #138496;
                margin: 0 0 8px 0;
                font-size: 15px;
                font-weight: 600;
            }}
            .optimization-item p {{
                margin: 0 0 8px 0;
                color: #495057;
                font-size: 13px;
            }}
            .optimization-item strong {{
                color: #0c5460;
            }}
            .footer {{
                text-align: center;
                margin-top: 50px;
                padding-top: 20px;
                border-top: 2px solid #007bff;
                color: #6c757d;
                font-size: 12px;
            }}
            @media print {{
                .section {{
                    page-break-inside: avoid;
                    margin-bottom: 20px;
                }}
                body {{
                    background: white;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>{project_name}</h1>
            <p>Comprehensive Project Plan with Time Tracking & Analytics</p>
            <p>Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="project-info">
            <h3>Project Overview</h3>
            <p><strong>Goal:</strong> {goal}</p>
            <p><strong>Start Date:</strong> {start_date}</p>
            <p><strong>Deadline:</strong> {deadline}</p>
            <p><strong>Hours per Week:</strong> {hours_per_week}</p>
            <p><strong>Generated:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        {time_tracking_summary}
        
        <div class="section">
            <h2>Tasks & Milestones with Time Tracking</h2>
            <table>
                <thead>
                    <tr>
                        <th>Task</th>
                        <th>Milestone</th>
                        <th>Estimated Hours</th>
                        <th>Actual Hours</th>
                        <th>Variance</th>
                        <th>Priority</th>
                        <th>Status</th>
                        <th>Dependencies</th>
                    </tr>
                </thead>
                <tbody>
                    {task_rows}
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>Weekly Schedule</h2>
            <table>
                <thead>
                    <tr>
                        <th>Week Start</th>
                        <th>Week</th>
                        <th>Task</th>
                        <th>Milestone</th>
                        <th>Hours Assigned</th>
                    </tr>
                </thead>
                <tbody>
                    {schedule_rows}
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>Risk Analysis</h2>
            <table>
                <thead>
                    <tr>
                        <th>Risk Description</th>
                        <th>Probability</th>
                        <th>Impact</th>
                        <th>Severity</th>
                        <th>Mitigation Strategy</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join([f'''
                    <tr>
                        <td><strong>{risk.get('description', '')}</strong></td>
                        <td>{risk.get('probability', '')}</td>
                        <td>{risk.get('impact', '')}</td>
                        <td><span style="font-weight: bold; color: {{
                            '#dc3545' if risk.get('severity', '') == 'High' else
                            '#ffc107' if risk.get('severity', '') == 'Medium' else '#28a745'
                        }};">{risk.get('severity', '')}</span></td>
                        <td>{risk.get('mitigation', '')}</td>
                    </tr>
                    ''' for risk in risks])}
                </tbody>
            </table>
        </div>
        
        <div class="section">
            <h2>Optimization Suggestions</h2>
            {''.join([f'''
            <div class="optimization-item">
                <h5>{opt.get('title', '')} ({opt.get('category', '')})</h5>
                <p>{opt.get('description', '')}</p>
                <p><strong>Impact:</strong> {opt.get('impact', '')}</p>
            </div>
            ''' for opt in optimizations])}
        </div>
        
        {performance_section}
        
        <div class="footer">
            <p>Generated by Plannerium - Intelligent Multi-Agent Planning System</p>
            <p>Comprehensive project planning with AI-powered insights and time tracking</p>
        </div>
    </body>
    </html>
    """
    
    return html_template

def calculate_time_statistics(project_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate time-related statistics for the project."""
    try:
        tasks = project_data.get('tasks', [])
        time_tracking = project_data.get('time_tracking', {})
        deadline = project_data.get('deadline', '')
        
        # Calculate total estimated and actual hours
        total_estimated = sum(task.get('estimated_hours', 0) for task in tasks)
        total_actual = sum(
            time_data.get('actual', 0)
            for time_data in time_tracking.get('actualTimes', {}).values()
        )
        
        # Calculate variance
        variance = total_actual - total_estimated
        
        # Calculate progress
        total_tasks = len(tasks)
        completed_tasks = len([
            task for task in tasks
            if time_tracking.get('taskTimers', {}).get(task.get('id', ''), {}).get('completed', False)
        ])
        progress_percentage = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
        
        # Calculate time left
        time_left = "N/A"
        if deadline:
            try:
                from datetime import datetime, timedelta
                deadline_date = datetime.fromisoformat(deadline.replace('Z', '+00:00'))
                now = datetime.now()
                time_remaining = deadline_date - now
                if time_remaining.total_seconds() > 0:
                    days = time_remaining.days
                    hours = time_remaining.seconds // 3600
                    time_left = f"{days} days, {hours} hours"
                else:
                    time_left = "Overdue"
            except:
                time_left = "Invalid date"
        
        # Check if on track
        expected_progress = 50  # Example: 50% of project time should be complete
        on_track = progress_percentage >= expected_progress
        
        return {
            'total_estimated': total_estimated,
            'total_actual': total_actual,
            'variance': variance,
            'progress_percentage': progress_percentage,
            'completed_tasks': completed_tasks,
            'total_tasks': total_tasks,
            'time_left': time_left,
            'on_track': on_track
        }
    except Exception as e:
        print(f"Error calculating time statistics: {e}")
        return {}


def generate_docx(project_data: Dict[str, Any]) -> bytes:
    """Generate a Word (.docx) document from project data."""
    try:
        from docx import Document
        from docx.shared import Inches, Pt, Cm, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.enum.table import WD_TABLE_ALIGNMENT

        doc = Document()

        # -- Styles --
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Calibri'
        font.size = Pt(11)

        project_name = project_data.get('project_name', 'Project Plan')
        goal = project_data.get('goal', 'No goal specified')
        start_date = project_data.get('start_date', '')
        deadline = project_data.get('deadline', '')
        hours_per_week = project_data.get('hours_per_week', 0)

        # -- Title --
        title = doc.add_heading(project_name, level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph(f'Generated on: {datetime.now().strftime("%Y-%m-%d %H:%M")}').alignment = WD_ALIGN_PARAGRAPH.CENTER
        doc.add_paragraph('')

        # -- Project Overview --
        doc.add_heading('Project Overview', level=1)
        doc.add_paragraph(f'Goal: {goal}')
        doc.add_paragraph(f'Start Date: {start_date}')
        doc.add_paragraph(f'Deadline: {deadline}')
        doc.add_paragraph(f'Hours per Week: {hours_per_week}')
        doc.add_paragraph('')

        # -- Tasks Table --
        tasks = project_data.get('tasks', [])
        if tasks:
            doc.add_heading('Tasks & Milestones', level=1)
            table = doc.add_table(rows=1, cols=5)
            table.style = 'Table Grid'
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            hdr = table.rows[0].cells
            headers = ['Task', 'Milestone', 'Est. Hours', 'Priority', 'Dependencies']
            for i, h in enumerate(headers):
                hdr[i].text = h
                for paragraph in hdr[i].paragraphs:
                    for run in paragraph.runs:
                        run.bold = True

            for task in tasks:
                row = table.add_row().cells
                row[0].text = task.get('title', '')
                row[1].text = task.get('milestone', '')
                row[2].text = str(task.get('estimated_hours', 0))
                row[3].text = task.get('priority_label', '')
                row[4].text = ', '.join(task.get('dependencies', []))
            doc.add_paragraph('')

        # -- Schedule Table --
        schedule = project_data.get('schedule', [])
        if schedule:
            doc.add_heading('Weekly Schedule', level=1)
            table = doc.add_table(rows=1, cols=5)
            table.style = 'Table Grid'
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            hdr = table.rows[0].cells
            headers = ['Week Start', 'Week #', 'Task', 'Milestone', 'Hours']
            for i, h in enumerate(headers):
                hdr[i].text = h
                for paragraph in hdr[i].paragraphs:
                    for run in paragraph.runs:
                        run.bold = True

            for week in schedule:
                for task in week.get('tasks', []):
                    row = table.add_row().cells
                    row[0].text = week.get('week_start', '')
                    row[1].text = str(week.get('week_number', ''))
                    row[2].text = task.get('task_title', '')
                    row[3].text = task.get('milestone', '')
                    row[4].text = str(task.get('hours_assigned', 0))
            doc.add_paragraph('')

        # -- Risk Analysis --
        risks = project_data.get('risks', [])
        if risks:
            doc.add_heading('Risk Analysis', level=1)
            table = doc.add_table(rows=1, cols=5)
            table.style = 'Table Grid'
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            hdr = table.rows[0].cells
            headers = ['Risk', 'Probability', 'Impact', 'Severity', 'Mitigation']
            for i, h in enumerate(headers):
                hdr[i].text = h
                for paragraph in hdr[i].paragraphs:
                    for run in paragraph.runs:
                        run.bold = True

            for risk in risks:
                row = table.add_row().cells
                row[0].text = risk.get('description', '')
                row[1].text = risk.get('probability', '')
                row[2].text = risk.get('impact', '')
                row[3].text = risk.get('severity', '')
                row[4].text = risk.get('mitigation', '')
            doc.add_paragraph('')

        # -- Optimizations --
        optimizations = project_data.get('optimizations', [])
        if optimizations:
            doc.add_heading('Optimization Suggestions', level=1)
            for opt in optimizations:
                doc.add_heading(f"{opt.get('title', '')} ({opt.get('category', '')})", level=2)
                doc.add_paragraph(opt.get('description', ''))
                doc.add_paragraph(f"Impact: {opt.get('impact', '')}")

        # -- Footer --
        doc.add_paragraph('')
        footer = doc.add_paragraph('Generated by Plannerium — Intelligent Multi-Agent Planning System')
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Save to bytes
        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    except Exception as e:
        print(f"Error generating DOCX: {e}")
        return b""


def generate_xlsx(project_data: Dict[str, Any]) -> bytes:
    """Generate an Excel (.xlsx) workbook from project data."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

        wb = Workbook()

        # Shared styles
        header_font = Font(name='Calibri', bold=True, size=12, color='FFFFFF')
        header_fill = PatternFill(start_color='007BFF', end_color='007BFF', fill_type='solid')
        header_alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell_alignment = Alignment(vertical='top', wrap_text=True)
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )

        def style_header_row(ws, headers, row=1):
            for col_idx, header in enumerate(headers, 1):
                cell = ws.cell(row=row, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_alignment
                cell.border = thin_border

        def auto_width(ws):
            for col in ws.columns:
                max_length = 0
                col_letter = col[0].column_letter
                for cell in col:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                ws.column_dimensions[col_letter].width = min(max_length + 4, 50)

        # ---- Sheet 1: Tasks ----
        ws_tasks = wb.active
        ws_tasks.title = 'Tasks'
        task_headers = ['Title', 'Description', 'Milestone', 'Est. Hours', 'Priority', 'Dependencies', 'Status']
        style_header_row(ws_tasks, task_headers)

        tasks = project_data.get('tasks', [])
        for i, task in enumerate(tasks, 2):
            ws_tasks.cell(row=i, column=1, value=task.get('title', '')).alignment = cell_alignment
            ws_tasks.cell(row=i, column=2, value=task.get('description', '')).alignment = cell_alignment
            ws_tasks.cell(row=i, column=3, value=task.get('milestone', '')).alignment = cell_alignment
            ws_tasks.cell(row=i, column=4, value=task.get('estimated_hours', 0)).alignment = cell_alignment
            ws_tasks.cell(row=i, column=5, value=task.get('priority_label', '')).alignment = cell_alignment
            ws_tasks.cell(row=i, column=6, value=', '.join(task.get('dependencies', []))).alignment = cell_alignment
            ws_tasks.cell(row=i, column=7, value='Completed' if task.get('completed') else 'Pending').alignment = cell_alignment
            for c in range(1, 8):
                ws_tasks.cell(row=i, column=c).border = thin_border
        auto_width(ws_tasks)

        # ---- Sheet 2: Schedule ----
        ws_schedule = wb.create_sheet('Schedule')
        schedule_headers = ['Week Start', 'Week #', 'Task', 'Milestone', 'Hours Assigned']
        style_header_row(ws_schedule, schedule_headers)

        schedule = project_data.get('schedule', [])
        row_idx = 2
        for week in schedule:
            for task in week.get('tasks', []):
                ws_schedule.cell(row=row_idx, column=1, value=week.get('week_start', '')).alignment = cell_alignment
                ws_schedule.cell(row=row_idx, column=2, value=week.get('week_number', '')).alignment = cell_alignment
                ws_schedule.cell(row=row_idx, column=3, value=task.get('task_title', '')).alignment = cell_alignment
                ws_schedule.cell(row=row_idx, column=4, value=task.get('milestone', '')).alignment = cell_alignment
                ws_schedule.cell(row=row_idx, column=5, value=task.get('hours_assigned', 0)).alignment = cell_alignment
                for c in range(1, 6):
                    ws_schedule.cell(row=row_idx, column=c).border = thin_border
                row_idx += 1
        auto_width(ws_schedule)

        # ---- Sheet 3: Risks ----
        ws_risks = wb.create_sheet('Risks')
        risk_headers = ['Risk Description', 'Probability', 'Impact', 'Severity', 'Mitigation']
        style_header_row(ws_risks, risk_headers)

        risks = project_data.get('risks', [])
        for i, risk in enumerate(risks, 2):
            ws_risks.cell(row=i, column=1, value=risk.get('description', '')).alignment = cell_alignment
            ws_risks.cell(row=i, column=2, value=risk.get('probability', '')).alignment = cell_alignment
            ws_risks.cell(row=i, column=3, value=risk.get('impact', '')).alignment = cell_alignment
            ws_risks.cell(row=i, column=4, value=risk.get('severity', '')).alignment = cell_alignment
            ws_risks.cell(row=i, column=5, value=risk.get('mitigation', '')).alignment = cell_alignment
            for c in range(1, 6):
                ws_risks.cell(row=i, column=c).border = thin_border
        auto_width(ws_risks)

        # ---- Sheet 4: Optimizations ----
        ws_opt = wb.create_sheet('Optimizations')
        opt_headers = ['Category', 'Title', 'Description', 'Impact', 'Priority']
        style_header_row(ws_opt, opt_headers)

        optimizations = project_data.get('optimizations', [])
        for i, opt in enumerate(optimizations, 2):
            ws_opt.cell(row=i, column=1, value=opt.get('category', '')).alignment = cell_alignment
            ws_opt.cell(row=i, column=2, value=opt.get('title', '')).alignment = cell_alignment
            ws_opt.cell(row=i, column=3, value=opt.get('description', '')).alignment = cell_alignment
            ws_opt.cell(row=i, column=4, value=opt.get('impact', '')).alignment = cell_alignment
            ws_opt.cell(row=i, column=5, value=opt.get('priority', '')).alignment = cell_alignment
            for c in range(1, 6):
                ws_opt.cell(row=i, column=c).border = thin_border
        auto_width(ws_opt)

        # Save to bytes
        buffer = io.BytesIO()
        wb.save(buffer)
        return buffer.getvalue()

    except Exception as e:
        print(f"Error generating XLSX: {e}")
        return b""