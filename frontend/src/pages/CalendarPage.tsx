import { useState, useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { fetchCalendarEvents } from '../services/api';
import { format, startOfMonth, endOfMonth, startOfWeek, endOfWeek, addDays, addMonths, subMonths, isSameMonth, isSameDay } from 'date-fns';

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

export default function CalendarPage() {
  const [currentMonth, setCurrentMonth] = useState(new Date());

  const monthStart = startOfMonth(currentMonth);
  const monthEnd = endOfMonth(currentMonth);
  const calStart = startOfWeek(monthStart);
  const calEnd = endOfWeek(monthEnd);

  const { data: events } = useQuery({
    queryKey: ['calendar', format(monthStart, 'yyyy-MM-dd'), format(monthEnd, 'yyyy-MM-dd')],
    queryFn: () => fetchCalendarEvents(
      format(monthStart, 'yyyy-MM-dd'),
      format(monthEnd, 'yyyy-MM-dd')
    ),
  });

  const eventsByDate = useMemo(() => {
    const map: Record<string, typeof events> = {};
    events?.forEach(event => {
      const key = event.date;
      if (!map[key]) map[key] = [];
      map[key]!.push(event);
    });
    return map;
  }, [events]);

  const cells = useMemo(() => {
    const rows: Date[][] = [];
    let day = calStart;
    while (day <= calEnd) {
      const week: Date[] = [];
      for (let i = 0; i < 7; i++) {
        week.push(day);
        day = addDays(day, 1);
      }
      rows.push(week);
    }
    return rows;
  }, [calStart, calEnd]);

  return (
    <div>
      <div className="page-header">
        <h2>Calendar</h2>
        <p>Upcoming key dates, deadlines, and hearing dates</p>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <button className="btn btn-sm" onClick={() => setCurrentMonth(subMonths(currentMonth, 1))}>
          <ChevronLeft size={14} /> Previous
        </button>
        <h3>{format(currentMonth, 'MMMM yyyy')}</h3>
        <button className="btn btn-sm" onClick={() => setCurrentMonth(addMonths(currentMonth, 1))}>
          Next <ChevronRight size={14} />
        </button>
      </div>

      <div className="calendar-grid">
        {DAYS.map(day => (
          <div key={day} className="calendar-header-cell">{day}</div>
        ))}

        {cells.flat().map((day, idx) => {
          const dateKey = format(day, 'yyyy-MM-dd');
          const dayEvents = eventsByDate[dateKey] || [];
          const isOtherMonth = !isSameMonth(day, currentMonth);
          const isToday = isSameDay(day, new Date());

          return (
            <div
              key={idx}
              className={`calendar-cell ${isOtherMonth ? 'calendar-cell-other-month' : ''}`}
              style={isToday ? { background: '#f0f7ff' } : undefined}
            >
              <div className="calendar-cell-date" style={isToday ? { color: 'var(--accent)' } : undefined}>
                {format(day, 'd')}
              </div>
              {dayEvents.map(event => (
                <Link
                  key={event.id}
                  to={`/items/${event.regulatory_item_id}`}
                  className={`calendar-event ${event.urgency === 'immediate' ? 'calendar-event-immediate' : ''}`}
                  title={`${event.regulatory_item_title}: ${event.description}`}
                >
                  {event.description}
                </Link>
              ))}
            </div>
          );
        })}
      </div>

      {events && events.length > 0 && (
        <div className="card" style={{ marginTop: 20 }}>
          <h3 style={{ fontSize: 14, marginBottom: 12 }}>Upcoming Events</h3>
          <table>
            <thead>
              <tr><th>Date</th><th>Description</th><th>Item</th><th>Urgency</th></tr>
            </thead>
            <tbody>
              {events.map(event => (
                <tr key={event.id}>
                  <td>{event.date}</td>
                  <td>{event.description}</td>
                  <td><Link to={`/items/${event.regulatory_item_id}`}>{event.regulatory_item_title}</Link></td>
                  <td><span className={`badge badge-${event.urgency || 'background'}`}>{event.urgency || 'N/A'}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
