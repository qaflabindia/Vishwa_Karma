# Plan Progress Tracking on Dashboard - Implementation Plan (REVISED)

## 📋 Current State
- Dashboard shows project overview with phase progress
- Dashboard shows matrix status and validation status per stakeholder
- No visibility into backlog execution progress

## 🎯 Target State (REVISED)
- Add a **"Plan Execution Progress"** section to Dashboard
- Show progress for all stakeholders that have generated backlogs
- Track status of backlog items (Not Started, In Progress, Completed, Blocked)
- Provide quick overview of execution health
- Allow status updates directly from Dashboard OR from Plan screen

## 🏗️ Implementation Plan (REVISED)

### Phase 1: Database Schema Extension
**Task 1.1:** Extend backlog item structure in plan artifacts
- Add `status` field: "Not Started", "In Progress", "Completed", "Blocked"
- Add `progress_notes` field: Optional notes
- Add `assigned_to` field: Who is working on it
- Add `start_date` and `completion_date` fields
- Add `last_updated` timestamp

**No database migration needed** - stored in plan artifact JSON

### Phase 2: Dashboard UI - Add Progress Section
**Task 2.1:** Add "Plan Execution Progress" section to Dashboard
- Position: Below "Validation Status" section
- Show progress for each stakeholder with a generated plan
- Display:
  - Stakeholder name
  - Total items
  - Completion percentage
  - Status breakdown (Not Started / In Progress / Completed / Blocked)
  - Visual progress bar

**Task 2.2:** Dashboard Layout
```
┌─────────────────────────────────────────────────────────┐
│ Dashboard - Project: BxGT                               │
├─────────────────────────────────────────────────────────┤
│ [Existing sections: Phase Progress, Matrix Status, etc]│
├─────────────────────────────────────────────────────────┤
│ Plan Execution Progress                                 │
├─────────────────────────────────────────────────────────┤
│ ✅ Sales                                                │
│ [████████████░░░░░░░░] 60% (3/5 items)                 │
│ ⚪ 1  🔵 1  🟢 3  🔴 0                                  │
│                                                          │
│ ✅ Governance                                           │
│ [████████████████████] 100% (4/4 items)                │
│ ⚪ 0  🔵 0  🟢 4  🔴 0                                  │
│                                                          │
│ ⚪ Operations (No plan yet)                             │
└─────────────────────────────────────────────────────────┘
```

### Phase 3: Plan Screen - Add Status Column
**Task 3.1:** Add Status column to Plan screen table
- Insert after "ID" column
- Dropdown to change status
- Color-coded badges
- Auto-save on change

**Task 3.2:** Keep Plan screen simple
- Just add status column to existing table
- No need for complex dialogs
- Status changes auto-save to database

### Phase 4: Progress Tracking Logic
**Task 4.1:** Status Update Handler (Plan Screen)
- When user changes status in dropdown
- Auto-set dates (start_date, completion_date)
- Save to database
- Trigger Dashboard refresh

**Task 4.2:** Progress Calculation (Dashboard)
- For each stakeholder with a plan:
  - Count items by status
  - Calculate completion percentage
  - Determine overall health (on track / at risk / blocked)

**Task 4.3:** Dashboard Refresh
- When navigating to Dashboard, recalculate progress
- Show latest status from all plans

## 📊 Detailed Implementation

### Dashboard Changes (dashboard_screen.py)

**Add new section after validation status:**
```python
def add_plan_progress_section(self):
    """Add plan execution progress section"""
    progress_group = QGroupBox("Plan Execution Progress")
    progress_layout = QVBoxLayout()
    
    # For each stakeholder with a plan
    for stakeholder in all_stakeholders:
        plan = get_plan_for_stakeholder(stakeholder)
        if plan:
            # Show progress widget
            widget = self.create_progress_widget(stakeholder, plan)
            progress_layout.addWidget(widget)
    
    progress_group.setLayout(progress_layout)
    self.main_layout.addWidget(progress_group)

def create_progress_widget(self, stakeholder, plan):
    """Create progress widget for one stakeholder"""
    widget = QWidget()
    layout = QVBoxLayout()
    
    # Header: Stakeholder name
    header = QLabel(f"✅ {stakeholder}")
    layout.addWidget(header)
    
    # Calculate stats
    stats = self.calculate_plan_stats(plan)
    
    # Progress bar
    progress_bar = QProgressBar()
    progress_bar.setValue(stats['completion_percent'])
    layout.addWidget(progress_bar)
    
    # Status counts
    status_label = QLabel(
        f"⚪ {stats['not_started']}  "
        f"🔵 {stats['in_progress']}  "
        f"🟢 {stats['completed']}  "
        f"🔴 {stats['blocked']}"
    )
    layout.addWidget(status_label)
    
    widget.setLayout(layout)
    return widget

def calculate_plan_stats(self, plan):
    """Calculate progress statistics"""
    items = plan.get('items', [])
    total = len(items)
    
    not_started = sum(1 for i in items if i.get('status') == 'Not Started')
    in_progress = sum(1 for i in items if i.get('status') == 'In Progress')
    completed = sum(1 for i in items if i.get('status') == 'Completed')
    blocked = sum(1 for i in items if i.get('status') == 'Blocked')
    
    completion_percent = int((completed / total) * 100) if total > 0 else 0
    
    return {
        'total': total,
        'not_started': not_started,
        'in_progress': in_progress,
        'completed': completed,
        'blocked': blocked,
        'completion_percent': completion_percent
    }
```

### Plan Screen Changes (plan_screen.py)

**Add Status column to table:**
```python
def __init__(self, ...):
    # Change table from 8 columns to 9 columns
    self.table = QTableWidget(0, 9)
    self.table.setHorizontalHeaderLabels([
        "ID", "Status", "Title", "Priority", "Effort", 
        "Responsible", "Accountable", "Consulted", "Informed"
    ])

def display_plan(self):
    """Display backlog with status column"""
    for row, item in enumerate(items):
        # ... existing code for ID, Title, etc.
        
        # Status column (index 1)
        status = item.get('status', 'Not Started')
        status_combo = QComboBox()
        status_combo.addItems(['Not Started', 'In Progress', 'Completed', 'Blocked'])
        status_combo.setCurrentText(status)
        status_combo.currentTextChanged.connect(
            lambda new_status, r=row: self.on_status_changed(r, new_status)
        )
        
        # Apply color coding
        if status == 'Completed':
            status_combo.setStyleSheet("background-color: #d4edda;")
        elif status == 'In Progress':
            status_combo.setStyleSheet("background-color: #d1ecf1;")
        elif status == 'Blocked':
            status_combo.setStyleSheet("background-color: #f8d7da;")
        
        self.table.setCellWidget(row, 1, status_combo)

def on_status_changed(self, row, new_status):
    """Handle status change"""
    # Update item in current_plan
    item = self.current_plan['items'][row]
    item['status'] = new_status
    item['last_updated'] = datetime.now().isoformat()
    
    # Auto-set dates
    if new_status == 'In Progress' and not item.get('start_date'):
        item['start_date'] = datetime.now().date().isoformat()
    elif new_status == 'Completed':
        item['completion_date'] = datetime.now().date().isoformat()
    
    # Save to database
    self.save_plan_progress()

def save_plan_progress(self):
    """Save updated plan with progress"""
    self.db_manager.save_artifact(
        self.current_project.id, 
        "plan", 
        self.current_plan['version'], 
        self.current_plan,
        context=self.selected_stakeholder
    )
```

## 📝 Task Checklist

### Phase 1: Database Schema
- [ ] Task 1.1: Extend plan artifact item structure with status fields

### Phase 2: Dashboard UI
- [ ] Task 2.1: Add "Plan Execution Progress" section
- [ ] Task 2.2: Create progress widget for each stakeholder
- [ ] Task 2.3: Add progress calculation logic

### Phase 3: Plan Screen Updates
- [ ] Task 3.1: Add Status column to table
- [ ] Task 3.2: Add status dropdown with color coding
- [ ] Task 3.3: Implement status change handler

### Phase 4: Integration
- [ ] Task 4.1: Auto-save status changes
- [ ] Task 4.2: Refresh Dashboard when status changes
- [ ] Task 4.3: Handle legacy plans (default to "Not Started")

## ⏱️ Estimated Effort
- Phase 1: 10 minutes
- Phase 2: 45 minutes (Dashboard changes)
- Phase 3: 30 minutes (Plan screen changes)
- Phase 4: 15 minutes (Integration)
- **Total: ~1.5 hours**

## 🎨 Visual Design

### Dashboard Progress Section
- Clean, compact view
- One row per stakeholder
- Progress bar with percentage
- Status icons with counts
- Click to navigate to Plan screen (optional enhancement)

### Plan Screen Status Column
- Dropdown for easy editing
- Color-coded backgrounds
- Auto-save on change
- No complex dialogs needed

## 🚀 Non-Disruptive Implementation
1. **Dashboard**: Add new section at bottom, doesn't affect existing sections
2. **Plan Screen**: Insert status column, shift other columns right
3. **Backward Compatible**: Legacy plans default all items to "Not Started"
4. **Optional**: Users can ignore status tracking if they want

## ⚠️ Edge Cases
1. **No plans generated**: Show "No plans to track"
2. **All items completed**: Show success message
3. **Items blocked**: Highlight in red on Dashboard
4. **Legacy plans**: Auto-populate status as "Not Started"

---

**Key Change from Original Plan:**
- ✅ Progress tracking **displayed on Dashboard** (not Plan screen)
- ✅ Status **editing on Plan screen** (simple dropdown column)
- ✅ Dashboard shows **overview across all stakeholders**
- ✅ Simpler, cleaner implementation

**Ready to proceed with this revised approach?**
