import { useEffect, useState } from 'react';
import api from '../api/axios';

// The list of bases from the server, fetched once and shared by every page
let cache = null;

export default function useBases() {
  const [bases, setBases] = useState(cache || []);

  useEffect(() => {
    if (cache) return;
    api.get('/bases').then(({ data }) => {
      cache = data;
      setBases(data);
    }).catch(() => {});
  }, []);

  return bases;
}
