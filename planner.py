import sys
from itertools import combinations


def _read_input():
    data = sys.stdin.read().split()
    p = [0]
    def take(n=1):
        vals = data[p[0]:p[0] + n]; p[0] += n
        return vals

    N, D, H = int(take()[0]), int(take()[0]), int(take()[0])

    users = []
    for _ in range(N):
        name = take()[0]
        budget = int(take()[0]); energy = int(take()[0])
        k = int(take()[0])
        tags = set(take(k))
        users.append({'name': name, 'budget': budget,
                      'energy': energy, 'tags': tags, 'active': True})

    A = int(take()[0])
    activities = {}
    for _ in range(A):
        aid = int(take()[0]); aname = take()[0]
        cost = int(take()[0]); dur = int(take()[0])
        ec = int(take()[0]); tag = take()[0]
        activities[aid] = {'id': aid, 'name': aname, 'cost': cost,
                           'duration': dur, 'energy': ec, 'tag': tag}

    E = int(take()[0])
    events = []
    for _ in range(E):
        etype = take()[0]
        if etype == 'DROP':
            day = take()[0]; user = take()[0]
            events.append(f"DROP {day} {user}")
        elif etype == 'WEATHER':
            day = take()[0]; tag = take()[0]
            events.append(f"WEATHER {day} {tag}")
        elif etype == 'FATIGUE':
            day = take()[0]; user = take()[0]; ne = take()[0]
            events.append(f"FATIGUE {day} {user} {ne}")
        elif etype == 'BUDGET':
            day = take()[0]; user = take()[0]; nb = take()[0]
            events.append(f"BUDGET {day} {user} {nb}")
    return N, D, H, users, activities, events


def fmt_day(day, ids, cost, sat):
    """Format one day line exactly as required by the judge."""
    if not ids:
        return f"Day {day}: REST | cost=0 satisfaction=0"
    return (f"Day {day}: "
            f"{' '.join(str(i) for i in sorted(ids))}"
            f" | cost={cost} satisfaction={sat}")


def get_active_users(users):
    """Return list of active users."""
    return [u for u in users if u['active']]


def is_activity_eligible(activity_id, activity, day, used_activities, weather_blocks):
    """Check if activity is eligible on a given day."""
    if activity_id in used_activities:
        return False
    if activity['tag'] in weather_blocks.get(day, set()):
        return False
    return True


def calculate_satisfaction(activity_ids, activities, active_users):
    """Calculate satisfaction score for a subset of activities."""
    score = 0
    for aid in activity_ids:
        activity = activities[aid]
        tag = activity['tag']
        count = sum(1 for u in active_users if tag in u['tags'])
        score += count
    return score


def find_best_subset(eligible_ids, activities, active_users, H, min_budget, min_energy):
    """
    Find the best subset of activities that:
    1. Fits within time H
    2. Fits within min_budget (financial fairness)
    3. Fits within min_energy (stamina fairness)
    
    Uses lexicographical tie-breaking:
    Primary: maximize satisfaction (represented as -satisfaction)
    Secondary: minimize cost
    Tertiary: lexicographically smallest ID list
    """
    if not eligible_ids:
        return [], 0, 0
    
    best_subset = []
    best_cost = 0
    best_satisfaction = 0
    best_tuple = (0, float('inf'), [])  # (neg_satisfaction, cost, id_list)
    
    # Try all possible subsets (including empty set)
    for r in range(len(eligible_ids) + 1):
        for subset in combinations(sorted(eligible_ids), r):
            subset_list = list(subset)
            
            total_cost = sum(activities[aid]['cost'] for aid in subset_list)
            total_duration = sum(activities[aid]['duration'] for aid in subset_list)
            total_energy = sum(activities[aid]['energy'] for aid in subset_list)
            
            # Check feasibility
            if total_cost > min_budget or total_energy > min_energy or total_duration > H:
                continue
            
            satisfaction = calculate_satisfaction(subset_list, activities, active_users)
            
            # Lexicographical comparison: (-satisfaction, cost, id_list)
            current_tuple = (-satisfaction, total_cost, subset_list)
            
            if current_tuple < best_tuple:
                best_tuple = current_tuple
                best_subset = subset_list
                best_cost = total_cost
                best_satisfaction = satisfaction
    
    return best_subset, best_cost, best_satisfaction


def plan_day(day, users, activities, used_activities, weather_blocks, H):
    """Plan a single day and return (activity_ids, cost, satisfaction)."""
    active_users = get_active_users(users)
    
    if not active_users:
        return [], 0, 0
    
    min_budget = min(u['budget'] for u in active_users)
    min_energy = min(u['energy'] for u in active_users)
    
    # Find eligible activities for this day
    eligible_ids = [
        aid for aid in activities.keys()
        if is_activity_eligible(aid, activities[aid], day, used_activities, weather_blocks)
    ]
    
    best_ids, best_cost, best_satisfaction = find_best_subset(
        eligible_ids, activities, active_users, H, min_budget, min_energy
    )
    
    return best_ids, best_cost, best_satisfaction


def plan_trip(N, D, H, users, activities, events):
    lines = []
    lines.append("=== PLAN ===")
    
    # Track which activities have been used
    used_activities = set()
    
    # Track weather blocks per day
    weather_blocks = {}
    
    # Initial plan for all days
    daily_plans = {}
    for day in range(1, D + 1):
        activity_ids, cost, satisfaction = plan_day(day, users, activities, used_activities, weather_blocks, H)
        daily_plans[day] = (activity_ids, cost, satisfaction)
        used_activities.update(activity_ids)
        lines.append(fmt_day(day, activity_ids, cost, satisfaction))
    
    # Process events
    for event_idx, event_str in enumerate(events, 1):
        lines.append(f"=== EVENT {event_idx}: {event_str} ===")
        
        parts = event_str.split()
        event_type = parts[0]
        
        if event_type == 'WEATHER':
            day = int(parts[1])
            tag = parts[2]
            if day not in weather_blocks:
                weather_blocks[day] = set()
            weather_blocks[day].add(tag)
        
        elif event_type == 'DROP':
            day = int(parts[1])
            user_name = parts[2]
            for u in users:
                if u['name'] == user_name:
                    u['active'] = False
                    break
        
        elif event_type == 'FATIGUE':
            day = int(parts[1])
            user_name = parts[2]
            new_energy = int(parts[3])
            for u in users:
                if u['name'] == user_name:
                    u['energy'] = new_energy
                    break
        
        elif event_type == 'BUDGET':
            day = int(parts[1])
            user_name = parts[2]
            new_budget = int(parts[3])
            for u in users:
                if u['name'] == user_name:
                    u['budget'] = new_budget
                    break
        
        # Re-plan from event_day to D
        event_day = int(parts[1])
        
        # Activities used before event_day stay used
        used_before = set()
        for d in range(1, event_day):
            if d in daily_plans:
                used_before.update(daily_plans[d][0])
        
        # Replan days event_day to D
        for day in range(event_day, D + 1):
            activity_ids, cost, satisfaction = plan_day(day, users, activities, used_before, weather_blocks, H)
            daily_plans[day] = (activity_ids, cost, satisfaction)
            used_before.update(activity_ids)
            lines.append(fmt_day(day, activity_ids, cost, satisfaction))
    
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    _N, _D, _H, _users, _activities, _events = _read_input()
    sys.stdout.write(plan_trip(_N, _D, _H, _users, _activities, _events))
