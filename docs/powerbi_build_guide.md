# Open and check the Power BI project

Extract the complete ZIP to a short path on a Windows PC with Power BI Desktop. Open **powerbi/Expense.pbip**. Keep the adjacent Expense.Report and Expense.SemanticModel folders together. Enable Power BI project and enhanced report format support in Desktop's preview settings if your version requires it, then restart Desktop. Choose Home → Refresh to load the embedded tables. To incorporate changed CSVs, run python/build_powerbi.py before opening Desktop.

| Page | Action | Expected result |
|---|---|---|
| Monthly spending | Clear the two slicers. | ₹291,758.53 net, ₹4,818.00 refunded, 596 transactions. The category pie covers 12 categories and the trend covers 12 months. |
| Monthly spending | Enable drill mode on the line chart and click December. | The axis moves from month to transaction date. Select December in the month slicer to filter the cards to ₹30,677.63 net. |
| Monthly spending | Choose Uncategorised with month cleared. | 6 transactions, ₹3,144.21. Clear category and select February to see ₹899.00 refunded. |
| Expected budget alerts | Select December and BREACH. | Three category breaches and one overall breach. Overall shows ₹30,677.63 against ₹26,000. The exceptions are Python reference values. |
| Transaction detail | Filter the month and category. | Each refund has a negative signed amount and a unique transaction ID. |
| Monthly reconciliation | Compare the monthly KPI against docs/reconciliation_report.md. | All 12 differences should be zero. |

After these checks, use File → Save As and choose **Power BI Desktop file (.pbix)**. Save as powerbi/Expense_Dashboard.pbix. The brief asks for this file. The included PBIP is the editable source. On Mac, open demo/dashboard.html for the offline preview.

[Microsoft Power BI project documentation](https://learn.microsoft.com/power-bi/developer/projects/projects-overview)
