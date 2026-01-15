# Plan Progress Tracking - Implementation Plan

## 📋 Current State
- Plan screen shows backlog items in a table
- Users can edit RACI assignments
- Users can export to CSV
- No way to track execution progress

## 🎯 Target State
- Add a progress tracking section to Plan screen
- Track status of each backlog item (Not Started, In Progress, Completed, Blocked)
- Show visual progress indicators
- Allow users to update status and add notes
- Persist progress data to database

## 🏗️ Implementation Plan

### Phase 1: Database Schema Extension
**Task 1.1:** Extend backlog item structure
- Add `status` field: "Not Started", "In Progress", "Completed", "Blocked"
- Add `progress_notes` field: Text notes for each item
- Add `assigned_to` field: Who is currently working on it
- Add `start_date` field: When work began
- Add `completion_date` field: When completed
- Add `last_updated` field: Timestamp of last status change

**Updated Item Structure:**
```json
{
  "id": "ITEM-001",
  "title": "...",
  "status": "In Progress",
  "progress_notes": "Waiting for marketing approval",
  "assigned_to": "John Doe",
  "start_date": "2026-01-10",
  "completion_date": null,
  "last_updated": "2026-01-14T20:00:00",
  "priority": "High",
  "effort": 5,
  "raci": {...}
}
```

### Phase 2: UI Layout Changes
**Task 2.1:** Add Status Column to Table
- Insert new "Status" column after "ID" column
- Use color-coded badges:
  - ⚪ **Gray**: Not Started
  - 🔵 **Blue**: In Progress
  - 🟢 **Green**: Completed
  - 🔴 **Red**: Blocked
- Make status editable via dropdown

**Task 2.2:** Add Progress Summary Panel
- Show at top of screen (below stakeholder selection)
- Display:
  - Total items
  - Not Started count
  - In Progress count
  - Completed count
  - Blocked count
  - Overall completion percentage
  - Progress bar visualization

**Task 2.3:** Add Item Details Dialog
- Double-click on row to open details
- Show all item information
- Allow editing:
  - Status (dropdown)
  - Assigned To (text field)
  - Progress Notes (multi-line text)
  - Start/Completion dates (date pickers)
- Save button to persist changes

### Phase 3: Progress Tracking Logic
**Task 3.1:** Status Update Handlers
- When status changes to "In Progress":
  - Auto-set `start_date` if not already set
  - Auto-populate `assigned_to` from RACI Responsible if empty
- When status changes to "Completed":
  - Auto-set `completion_date`
  - Validate that all required fields are filled
- When status changes to "Blocked":
  - Require progress notes explaining the blocker

**Task 3.2:** Auto-save Progress
- Save progress data whenever status changes
- Update `last_updated` timestamp
- Persist to database as part of plan artifact

**Task 3.3:** Progress Calculation
- Calculate completion percentage: (Completed / Total) × 100
- Calculate velocity: Completed items per week
- Estimate completion date based on velocity

### Phase 4: Visual Enhancements
**Task 4.1:** Progress Dashboard
```
┌─────────────────────────────────────────────────────────┐
│ Progress Summary for: Sales                             │
├─────────────────────────────────────────────────────────┤
│ [████████████░░░░░░░░] 60% Complete (3 of 5 items)     │
│                                                          │
│ ⚪ Not Started: 1  🔵 In Progress: 1                    │
│ 🟢 Completed: 3    🔴 Blocked: 0                        │
│                                                          │
│ Estimated Completion: Jan 20, 2026                      │
└─────────────────────────────────────────────────────────┘
```

**Task 4.2:** Status Badges in Table
- Use QLabel with styled backgrounds
- Color-coded for quick visual scanning
- Show icon + text (e.g., "🔵 In Progress")

**Task 4.3:** Row Highlighting
- Completed items: Light green background
- Blocked items: Light red background
- In Progress: Light blue background
- Not Started: Default white

### Phase 5: Additional Features (Optional)
**Task 5.1:** Timeline View
- Gantt chart showing item timelines
- Visual representation of dependencies
- Drag-and-drop to reschedule

**Task 5.2:** Team View
- Group items by assigned person
- Show workload distribution
- Identify bottlenecks

**Task 5.3:** Export Progress Report
- Generate progress report PDF
- Include charts and metrics
- Export to project management tools (Jira, Asana)

## 📊 Detailed UI Mockup

### Updated Table Layout
```
┌──────┬────────────┬─────────┬──────────┬────────┬──────┬──────────────┬──────────────┬──────────┬──────────┐
│ ID   │ Status     │ Title   │ Priority │ Effort │ Resp │ Accountable  │ Consulted    │ Informed │ Actions  │
├──────┼────────────┼─────────┼──────────┼────────┼──────┼──────────────┼──────────────┼──────────┼──────────┤
│ 001  │ 🟢 Done    │ Launch  │ 🔴 High  │ 5 pts  │ Mktg │ CMO          │ Finance, IT  │ Board    │ [Details]│
│ 002  │ 🔵 Active  │ Config  │ 🔴 High  │ 8 pts  │ IT   │ CTO          │ Ops, Finance │ Stores   │ [Details]│
│ 003  │ ⚪ Pending │ Train   │ 🔴 High  │ 3 pts  │ HR   │ COO          │ Mktg, Ops    │ Stores   │ [Details]│
└──────┴────────────┴─────────┴──────────┴────────┴──────┴──────────────┴──────────────┴──────────┴──────────┘
```

### Item Details Dialog
```
┌─────────────────────────────────────────────────────────┐
│ Edit Item: ITEM-001                                     │
├─────────────────────────────────────────────────────────┤
│ Title: Launch 'Buy 1 Get 2' promotional campaign       │
│                                                          │
│ Status: [In Progress ▼]                                 │
│ Assigned To: [Marketing Team                         ] │
│                                                          │
│ Start Date: [2026-01-10 📅]                             │
│ Target Completion: [2026-01-15 📅]                      │
│                                                          │
│ Progress Notes:                                          │
│ ┌────────────────────────────────────────────────────┐ │
│ │ Marketing materials approved.                      │ │
│ │ Waiting for POS system configuration.              │ │
│ │ Training scheduled for Jan 12.                     │ │
│ └────────────────────────────────────────────────────┘ │
│                                                          │
│ Priority: High | Effort: 5 pts                          │
│ RACI: R: Marketing | A: CMO | C: Finance, IT            │
│                                                          │
│ [Save Changes] [Cancel]                                 │
└─────────────────────────────────────────────────────────┘
```

## 🔧 Technical Implementation

### File Changes
**1. plan_screen.py**
- Add status column to table
- Add progress summary widget
- Add item details dialog
- Add status update handlers
- Add auto-save logic

**2. Database (artifacts table)**
- No schema changes needed
- Progress data stored in plan artifact JSON
- Each item has extended fields

### Code Structure
```python
class PlanScreen(QWidget):
    def __init__(self, ...):
        # Existing code
        self.add_progress_summary()
        self.add_status_column()
        
    def add_progress_summary(self):
        """Add progress summary panel"""
        # Progress bar, stats, etc.
        
    def add_status_column(self):
        """Add status column to table"""
        # Modify table structure
        
    def display_plan(self):
        """Display backlog with status"""
        # Existing code + status display
        
    def on_status_changed(self, row, new_status):
        """Handle status change"""
        # Update item status
        # Auto-set dates
        # Save to database
        
    def show_item_details(self, row):
        """Show item details dialog"""
        # Open dialog with all fields
        
    def save_item_progress(self, item):
        """Save progress data"""
        # Update plan artifact
        # Persist to database
        
    def calculate_progress(self):
        """Calculate completion metrics"""
        # Return stats for summary panel
```

## ⏱️ Estimated Effort
- Phase 1 (Database): 15 minutes
- Phase 2 (UI Layout): 45 minutes
- Phase 3 (Logic): 30 minutes
- Phase 4 (Visual): 30 minutes
- **Total: ~2 hours**

## 📝 Task Checklist

### Phase 1: Database Schema
- [ ] Task 1.1: Extend item structure with progress fields

### Phase 2: UI Layout
- [ ] Task 2.1: Add Status column to table
- [ ] Task 2.2: Add Progress Summary panel
- [ ] Task 2.3: Create Item Details dialog

### Phase 3: Progress Logic
- [ ] Task 3.1: Implement status update handlers
- [ ] Task 3.2: Add auto-save functionality
- [ ] Task 3.3: Calculate progress metrics

### Phase 4: Visual Enhancements
- [ ] Task 4.1: Create progress dashboard widget
- [ ] Task 4.2: Add status badges
- [ ] Task 4.3: Implement row highlighting

## 🎨 Color Scheme
- **Not Started**: #95a5a6 (Gray)
- **In Progress**: #3498db (Blue)
- **Completed**: #27ae60 (Green)
- **Blocked**: #e74c3c (Red)

## 🚀 Implementation Strategy

### Non-Disruptive Approach
1. **Add, Don't Replace**: Add new columns and widgets without removing existing ones
2. **Backward Compatible**: Existing plans without status fields default to "Not Started"
3. **Optional Feature**: Progress tracking is optional, users can ignore it if desired
4. **Preserve Exports**: CSV export includes new status fields

### Testing Strategy
1. Generate backlog for a stakeholder
2. Update status of items
3. Verify progress summary updates
4. Test item details dialog
5. Verify data persistence
6. Test CSV export with status

## ⚠️ Edge Cases to Handle
1. **Legacy Plans**: Plans created before progress tracking → Default all to "Not Started"
2. **Empty Plans**: No items → Show "No items to track"
3. **All Completed**: 100% → Show success message
4. **All Blocked**: Show warning, suggest review
5. **Concurrent Edits**: Last write wins (simple approach)

## 🔄 Migration Strategy
- No database migration needed
- Existing plan artifacts automatically get default status values
- New fields are optional, won't break existing functionality

---

**Ready to proceed?** Please review and approve this plan, or suggest any changes you'd like!
