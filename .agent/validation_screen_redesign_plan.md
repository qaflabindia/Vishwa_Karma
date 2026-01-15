# Validation Screen Redesign - Implementation Plan

## 📋 Current State
- Validation screen shows only validation **issues** in a table
- User cannot see the actual matrix content
- No way to edit matrix cells after validation
- Issues are shown separately from the matrix

## 🎯 Target State
- Display the **full 60-cell matrix** (4 perspectives × 5 variables × 3 aspects)
- Highlight cells with validation issues in **RED**
- Highlight cells without issues in **GREEN**
- Make all cells **editable** by the user
- Allow user to fix issues directly in the matrix
- "Confirm & Proceed to Planning" button saves changes

## 🏗️ Implementation Plan

### Phase 1: Data Structure Changes
**Task 1.1:** Modify validation result processing
- When validation completes, map each issue to its corresponding matrix cell
- Create a lookup: `{(perspective, variable, aspect): issue_object}`
- Store both the matrix data and validation issues together

**Task 1.2:** Load matrix with validation overlay
- When stakeholder is selected, load the matrix artifact
- Load the validation artifact (if exists)
- Merge them to create a unified view

### Phase 2: UI Layout Redesign
**Task 2.1:** Replace issues table with matrix table
- Remove current 6-column issues table
- Create new table: 5 rows (variables) × 3 columns (aspects)
- Use tab widget or accordion for 4 perspectives
- OR: Create 4 separate tables stacked vertically

**Task 2.2:** Add visual indicators
- Cell background colors:
  - 🟢 **Green (#d4edda)**: No issues, validated
  - 🔴 **Red (#f8d7da)**: Has validation issues
  - ⚪ **White (#ffffff)**: Not yet validated
- Add tooltip on hover showing the validation issue text

**Task 2.3:** Make cells editable
- Enable `QTableWidget.setEditTriggers(QTableWidget.DoubleClicked)`
- Allow users to edit cell content directly
- Track which cells have been modified

### Phase 3: Validation Logic Updates
**Task 3.1:** Update display_report method
- Parse validation issues
- Load corresponding matrix cells
- Populate table with matrix content
- Apply color coding based on validation results

**Task 3.2:** Add cell editing handlers
- Capture cell changes via `itemChanged` signal
- Mark modified cells (e.g., with asterisk or different border)
- Store changes in memory

**Task 3.3:** Implement save functionality
- When "Confirm & Proceed" is clicked:
  - Collect all cell values from the table
  - Save updated matrix back to database
  - Optionally re-run validation on modified cells
  - Proceed to planning phase

### Phase 4: Enhanced User Experience
**Task 4.1:** Add issue summary panel
- Show count: "X issues found in Y cells"
- List issue severity breakdown (High/Medium/Low)
- Quick navigation to cells with issues

**Task 4.2:** Add validation re-run option
- After user edits cells, allow re-validation
- Button: "Re-validate Modified Cells"
- Update colors based on new validation results

**Task 4.3:** Add visual feedback
- Show "Modified" badge on edited cells
- Confirmation dialog before proceeding to planning
- Success message after saving changes

## 📊 Detailed Table Structure

### Option A: Tabbed Perspectives (Recommended)
```
┌─────────────────────────────────────────────────┐
│ Select Matrix: [✅ HR (Validated) ▼]  [Validate]│
├─────────────────────────────────────────────────┤
│ Tabs: [Investor] [Business] [Technology] [Ops] │
├─────────────────────────────────────────────────┤
│           │  Input   │  Process │  Output      │
├───────────┼──────────┼──────────┼──────────────┤
│ Who       │ 🟢 text  │ 🔴 text  │ 🟢 text      │
│ What      │ 🟢 text  │ 🟢 text  │ 🟢 text      │
│ When      │ 🟢 text  │ 🟢 text  │ 🔴 text      │
│ Where     │ 🟢 text  │ 🟢 text  │ 🟢 text      │
│ How       │ 🔴 text  │ 🟢 text  │ 🟢 text      │
└───────────┴──────────┴──────────┴──────────────┘
│ Issues: 3 High, 0 Medium, 0 Low                 │
│ [Re-validate] [Confirm & Proceed to Planning]   │
└─────────────────────────────────────────────────┘
```

### Option B: Stacked Tables (Alternative)
- 4 separate tables, one for each perspective
- Scrollable layout
- Each table: 5 rows × 3 columns

## 🔧 Technical Implementation Details

### Cell Color Coding Logic
```python
def get_cell_color(perspective, variable, aspect, validation_issues):
    key = (perspective, variable, aspect)
    if key in validation_issues:
        severity = validation_issues[key]['severity']
        if severity == 'High':
            return '#f8d7da'  # Light red
        elif severity == 'Medium':
            return '#fff3cd'  # Light yellow
        else:
            return '#d1ecf1'  # Light blue
    else:
        return '#d4edda'  # Light green (no issues)
```

### Data Flow
1. User selects stakeholder → Load matrix + validation
2. Display matrix in table with color coding
3. User edits cells → Track changes
4. User clicks "Confirm" → Save matrix → Proceed to planning

## ⚠️ Edge Cases to Handle
1. **No validation run yet**: Show all cells in white/neutral color
2. **Validation in progress**: Disable editing, show progress
3. **User edits validated cell**: Change color to indicate "modified, needs re-validation"
4. **Empty cells**: Show placeholder text, allow editing
5. **Very long cell content**: Enable word wrap, adjust row height

## 📝 Task Checklist

### Phase 1: Data Structure
- [ ] Task 1.1: Create issue-to-cell mapping function
- [ ] Task 1.2: Implement matrix + validation merger

### Phase 2: UI Layout
- [ ] Task 2.1: Replace issues table with matrix table
- [ ] Task 2.2: Implement color coding system
- [ ] Task 2.3: Enable cell editing

### Phase 3: Validation Logic
- [ ] Task 3.1: Rewrite display_report to show matrix
- [ ] Task 3.2: Add cell change tracking
- [ ] Task 3.3: Implement save on confirm

### Phase 4: UX Enhancements
- [ ] Task 4.1: Add issue summary panel
- [ ] Task 4.2: Add re-validation button
- [ ] Task 4.3: Add visual feedback for edits

## 🎨 Color Scheme
- **Green (#d4edda)**: Validated, no issues
- **Red (#f8d7da)**: High severity issue
- **Yellow (#fff3cd)**: Medium severity issue
- **Blue (#d1ecf1)**: Low severity issue
- **White (#ffffff)**: Not yet validated
- **Light gray (#f8f9fa)**: Modified, needs re-validation

## 🚀 Recommended Approach
**Option A (Tabbed)** is recommended because:
- Cleaner UI, less scrolling
- Easier to focus on one perspective at a time
- Matches the mental model of "switching perspectives"
- Better for 60-cell display

## ⏱️ Estimated Effort
- Phase 1: 30 minutes
- Phase 2: 45 minutes
- Phase 3: 30 minutes
- Phase 4: 30 minutes
- **Total: ~2 hours**

## 🔄 Migration Strategy
1. Keep current validation screen as backup
2. Implement new design in parallel
3. Test thoroughly with real validation data
4. Switch to new design
5. Remove old code

---

**Ready to proceed?** Please confirm which option (A or B) you prefer for the table layout, and I'll begin implementation.
