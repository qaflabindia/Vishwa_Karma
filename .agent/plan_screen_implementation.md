# Plan Screen - Implementation Plan
## Phase 7: Strategic Plan Generation with RACI Mapping

## 📋 Objective
Convert the validated 60-cell strategy matrix into actionable backlog items with RACI (Responsible, Accountable, Consulted, Informed) assignments.

## 🎯 Key Features

### 1. Plan Generation
- **Input**: Validated matrix (60 cells across all stakeholders)
- **Process**: LLM converts strategic statements into concrete action items
- **Output**: Prioritized backlog with RACI assignments

### 2. Backlog Item Structure
Each item should have:
- **ID**: Unique identifier (e.g., ITEM-001)
- **Title**: Short, actionable description
- **Description**: Detailed explanation
- **Source Cell**: Which matrix cell it came from (Perspective/Variable/Aspect)
- **Priority**: High / Medium / Low
- **Effort Estimate**: Story points or time estimate
- **RACI Assignments**:
  - **R** (Responsible): Who does the work
  - **A** (Accountable): Who owns the outcome
  - **C** (Consulted): Who provides input
  - **I** (Informed): Who needs to know

### 3. UI Layout

```
┌─────────────────────────────────────────────────────────┐
│ Phase 7: Strategic Plan                                 │
├─────────────────────────────────────────────────────────┤
│ [Generate Plan] [Export to CSV] [Export to Jira]        │
├─────────────────────────────────────────────────────────┤
│ Filter: [All ▼] [High Priority] [By Stakeholder ▼]      │
├─────────────────────────────────────────────────────────┤
│ ┌─────────────────────────────────────────────────────┐ │
│ │ ITEM-001 | High | 5 pts                             │ │
│ │ Launch "Buy 1 Get 2" promotional campaign           │ │
│ │ Source: Business/What/Output                        │ │
│ │ R: Marketing Team | A: CMO | C: Finance | I: Sales  │ │
│ │ [Edit] [Delete] [Move Up] [Move Down]               │ │
│ └─────────────────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ ITEM-002 | Medium | 3 pts                           │ │
│ │ Set up POS system for offer tracking                │ │
│ │ Source: Technology/How/Process                      │ │
│ │ R: IT Team | A: CTO | C: Operations | I: Finance    │ │
│ │ [Edit] [Delete] [Move Up] [Move Down]               │ │
│ └─────────────────────────────────────────────────────┘ │
│ ...                                                      │
├─────────────────────────────────────────────────────────┤
│ Total Items: 24 | High: 8 | Medium: 12 | Low: 4        │
│ [Confirm & Export]                                      │
└─────────────────────────────────────────────────────────┘
```

## 🏗️ Implementation Steps

### Step 1: LLM Prompt Design
Create a prompt that:
- Takes the validated matrix as input
- Analyzes each cell for actionable items
- Generates 15-30 backlog items (not 60 - consolidate related items)
- Assigns RACI roles based on stakeholder context
- Prioritizes based on strategic importance

**Prompt Template:**
```
You are a strategic planning expert. Convert this validated strategy matrix into actionable backlog items.

MATRIX:
{validated_matrix_cells}

INSTRUCTIONS:
1. Generate 15-30 concrete, actionable backlog items
2. Each item must be specific and measurable
3. Assign RACI roles:
   - R (Responsible): Who executes
   - A (Accountable): Who owns the outcome
   - C (Consulted): Who provides expertise
   - I (Informed): Who needs updates
4. Prioritize: High (strategic), Medium (important), Low (nice-to-have)
5. Estimate effort in story points (1-13)

OUTPUT FORMAT (JSON):
{
  "items": [
    {
      "id": "ITEM-001",
      "title": "...",
      "description": "...",
      "source_cell": {
        "perspective": "Business",
        "variable": "What",
        "aspect": "Output"
      },
      "priority": "High",
      "effort": 5,
      "raci": {
        "responsible": ["Marketing Team", "Sales Team"],
        "accountable": ["CMO"],
        "consulted": ["Finance", "Operations"],
        "informed": ["Board", "Investors"]
      }
    }
  ]
}
```

### Step 2: Plan Screen UI Components

**Components:**
1. **Header**: Title, Generate button, Export buttons
2. **Filter Bar**: Priority, Stakeholder, Search
3. **Backlog List**: Scrollable list of items
4. **Item Card**: Expandable card showing all details
5. **Summary Footer**: Stats and confirm button

### Step 3: Data Flow

1. User clicks "Generate Plan"
2. Load all validated matrices for the project
3. Send to LLM with plan generation prompt
4. Parse JSON response
5. Display items in list
6. Allow editing, reordering, filtering
7. Export to CSV/Jira/JSON

### Step 4: Export Functionality

**CSV Export:**
```csv
ID,Title,Description,Priority,Effort,Responsible,Accountable,Consulted,Informed,Source
ITEM-001,"Launch campaign","...",High,5,"Marketing Team",CMO,"Finance; Operations","Board; Investors",Business/What/Output
```

**Jira Export:**
- Generate Jira-compatible JSON
- Include custom fields for RACI
- Map priority to Jira priority levels

## 📊 Database Schema

Add new artifact type: `plan`

```python
{
  "type": "plan",
  "version": 1,
  "items": [...],
  "metadata": {
    "generated_at": "2026-01-14T20:40:00",
    "total_items": 24,
    "source_matrices": ["Governance", "Operations", "IT"]
  }
}
```

## 🎨 UI Design Details

### Item Card Design
```
┌─────────────────────────────────────────────────────────┐
│ 🔴 ITEM-001 | High Priority | 5 Story Points           │
│ Launch "Buy 1 Get 2" promotional campaign across stores │
│                                                          │
│ Description:                                             │
│ Execute a time-limited promotional offer where          │
│ customers purchasing one pizza receive two additional   │
│ pizzas. Coordinate with marketing, operations, and      │
│ finance to ensure smooth execution.                     │
│                                                          │
│ Source: Business / What / Output                        │
│                                                          │
│ RACI Assignment:                                         │
│ ✅ Responsible: Marketing Team, Sales Team              │
│ 👤 Accountable: CMO                                     │
│ 💬 Consulted: Finance, Operations                       │
│ 📢 Informed: Board, Investors                           │
│                                                          │
│ [✏️ Edit] [🗑️ Delete] [⬆️ Move Up] [⬇️ Move Down]      │
└─────────────────────────────────────────────────────────┘
```

### Priority Color Coding
- 🔴 **High**: Red badge, bold text
- 🟡 **Medium**: Yellow badge
- 🟢 **Low**: Green badge

## 🔧 Technical Implementation

### File: `plan_screen.py`

**Key Methods:**
- `generate_plan()`: Call LLM to create backlog
- `display_items()`: Render item cards
- `edit_item()`: Modify item details
- `reorder_items()`: Drag-and-drop or up/down buttons
- `export_csv()`: Generate CSV file
- `export_jira()`: Generate Jira import JSON
- `save_plan()`: Save to database

### LLM Provider Update

Add new prompt type: `plan_generate`

```python
def plan_generate(self, payload):
    matrices = payload["matrices"]  # All validated matrices
    intent = payload["intent"]
    
    prompt = f"""
    Generate actionable backlog items from these validated strategy matrices.
    
    Strategic Intent: {intent}
    
    Matrices: {json.dumps(matrices)}
    
    Create 15-30 specific, measurable action items with RACI assignments.
    """
    
    return self.generate(prompt, response_format="json")
```

## ⏱️ Estimated Effort
- LLM Prompt Design: 30 min
- Plan Screen UI: 1 hour
- Item Card Component: 30 min
- Export Functionality: 45 min
- Testing & Polish: 30 min
- **Total: ~3 hours**

## 🚀 Success Criteria

✅ Generate 15-30 actionable items from matrix
✅ Each item has complete RACI assignments
✅ Items are prioritized and estimated
✅ User can edit, reorder, delete items
✅ Export to CSV works
✅ Plan is saved to database
✅ UI is clean and professional

## 📝 Next Steps

1. **Confirm Design**: Review this plan
2. **Implement LLM Prompt**: Add plan_generate to llm_provider.py
3. **Build Plan Screen**: Create plan_screen.py
4. **Add Export**: Implement CSV/Jira export
5. **Test End-to-End**: Full workflow from intake to plan

---

**Ready to proceed?** Let me know if you want any changes to this design, or I can start implementing!
