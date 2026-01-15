from openpyxl import Workbook
from typing import List, Dict
from vishwakarma.app.models.schemas import MatrixArtifact, ValidationReport, PlanArtifact

class ExportService:
    @staticmethod
    def export_to_xlsx(filename: str, matrix: MatrixArtifact, validation: ValidationReport = None, plan: PlanArtifact = None):
        wb = Workbook()
        
        # Sheet 1: Matrix
        ws_matrix = wb.active
        ws_matrix.title = "Matrix"
        ws_matrix.append(["Perspective", "Variable", "Aspect", "Statement", "Stakeholder", "Version"])
        for cell in matrix.cells:
            ws_matrix.append([
                cell.perspective, cell.variable, cell.aspect, 
                cell.statement, matrix.stakeholder.value, matrix.version
            ])

        # Sheet 2: Validation
        if validation:
            ws_val = wb.create_sheet("Validation")
            ws_val.append(["Severity", "Perspective", "Variable", "Aspect", "Problem", "Suggestion"])
            for issue in validation.issues:
                ws_val.append([
                    issue.severity, issue.perspective, issue.variable, 
                    issue.aspect, issue.problem, issue.suggestion
                ])

        # Sheet 3: Backlog (Plan)
        if plan:
            ws_plan = wb.create_sheet("Backlog")
            ws_plan.append(["Epic", "Story", "Task", "OwnerRole", "EffortBucket", "Dependencies"])
            for epic in plan.epics:
                for story in epic.stories:
                    for task in story.tasks:
                        ws_plan.append([
                            epic.title, story.title, task.title, 
                            task.owner_role, task.effort_bucket, 
                            ", ".join(task.dependencies)
                        ])

            # Sheet 4: KPIs
            ws_kpis = wb.create_sheet("KPIs")
            ws_kpis.append(["Name", "Target", "Frequency", "Owner"])
            for kpi in plan.kpis:
                ws_kpis.append([kpi.name, kpi.target, kpi.frequency, kpi.owner])

        wb.save(filename)
