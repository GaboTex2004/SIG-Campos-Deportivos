import {get} from '../../shared/api/client'; import type {SportsCollection} from './sports.types';
export const fetchSports=(signal?:AbortSignal)=>get<SportsCollection>('/api/areas',signal);