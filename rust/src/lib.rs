#![forbid(unsafe_code)]

use std::collections::{BTreeMap, BTreeSet, VecDeque};

use crate::json::JsonValue;

pub mod json {
    use std::collections::BTreeMap;

    #[derive(Debug, Clone, PartialEq)]
    pub enum JsonValue {
        Null,
        Bool(bool),
        Int(i64),
        Float(f64),
        Str(String),
        Array(Vec<JsonValue>),
        Object(BTreeMap<String, JsonValue>),
    }

    impl JsonValue {
        pub fn as_str(&self) -> Option<&str> {
            match self {
                JsonValue::Str(s) => Some(s.as_str()),
                _ => None,
            }
        }

        pub fn as_bool(&self) -> Option<bool> {
            match self {
                JsonValue::Bool(b) => Some(*b),
                _ => None,
            }
        }

        pub fn as_f64(&self) -> Option<f64> {
            match self {
                JsonValue::Float(f) => Some(*f),
                JsonValue::Int(i) => Some(*i as f64),
                _ => None,
            }
        }

        pub fn as_i64(&self) -> Option<i64> {
            match self {
                JsonValue::Int(i) => Some(*i),
                JsonValue::Float(f) if f.is_finite() && f.fract() == 0.0 => Some(*f as i64),
                _ => None,
            }
        }

        pub fn as_array(&self) -> Option<&[JsonValue]> {
            match self {
                JsonValue::Array(a) => Some(a.as_slice()),
                _ => None,
            }
        }

        pub fn as_object(&self) -> Option<&BTreeMap<String, JsonValue>> {
            match self {
                JsonValue::Object(m) => Some(m),
                _ => None,
            }
        }

        pub fn to_json_string(&self) -> String {
            let mut out = String::new();
            self.write_json(&mut out);
            out
        }

        fn write_json(&self, out: &mut String) {
            match self {
                JsonValue::Null => out.push_str("null"),
                JsonValue::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
                JsonValue::Int(i) => out.push_str(&format!("{i}")),
                JsonValue::Float(n) => {
                    if !n.is_finite() {
                        out.push_str("null");
                    } else if *n == 0.0 {
                        out.push_str("0.0");
                    } else {
                        let s = format!("{n}");
                        out.push_str(&s);
                        if !s.contains('.') && !s.contains('e') && !s.contains('E') {
                            out.push_str(".0");
                        }
                    }
                }
                JsonValue::Str(s) => write_escaped_str(s, out),
                JsonValue::Array(arr) => {
                    out.push('[');
                    for (i, item) in arr.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        item.write_json(out);
                    }
                    out.push(']');
                }
                JsonValue::Object(map) => {
                    out.push('{');
                    for (i, (k, v)) in map.iter().enumerate() {
                        if i > 0 {
                            out.push(',');
                        }
                        write_escaped_str(k, out);
                        out.push(':');
                        v.write_json(out);
                    }
                    out.push('}');
                }
            }
        }
    }

    fn write_escaped_str(s: &str, out: &mut String) {
        out.push('"');
        for ch in s.chars() {
            match ch {
                '"' => out.push_str("\\\""),
                '\\' => out.push_str("\\\\"),
                '\x08' => out.push_str("\\b"),
                '\x0c' => out.push_str("\\f"),
                '\n' => out.push_str("\\n"),
                '\r' => out.push_str("\\r"),
                '\t' => out.push_str("\\t"),
                c if (c as u32) < 0x20 => {
                    out.push_str(&format!("\\u{:04x}", c as u32));
                }
                c => out.push(c),
            }
        }
        out.push('"');
    }

    pub fn parse_json(input: &str) -> Result<JsonValue, String> {
        let mut parser = Parser {
            bytes: input.as_bytes(),
            pos: 0,
        };
        let val = parser.parse_value()?;
        parser.skip_ws();
        if parser.pos != parser.bytes.len() {
            return Err("Trailing characters after JSON value".to_string());
        }
        Ok(val)
    }

    struct Parser<'a> {
        bytes: &'a [u8],
        pos: usize,
    }

    impl<'a> Parser<'a> {
        fn skip_ws(&mut self) {
            while self.pos < self.bytes.len() && self.bytes[self.pos].is_ascii_whitespace() {
                self.pos += 1;
            }
        }

        fn peek(&self) -> Option<u8> {
            self.bytes.get(self.pos).copied()
        }

        fn parse_value(&mut self) -> Result<JsonValue, String> {
            self.skip_ws();
            match self.peek() {
                Some(b'n') => self.parse_null(),
                Some(b't') | Some(b'f') => self.parse_bool(),
                Some(b'"') => self.parse_string().map(JsonValue::Str),
                Some(b'[') => self.parse_array(),
                Some(b'{') => self.parse_object(),
                Some(b'-') | Some(b'0'..=b'9') => self.parse_number(),
                _ => Err("Unexpected token in JSON".to_string()),
            }
        }

        fn parse_null(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"null") {
                self.pos += 4;
                Ok(JsonValue::Null)
            } else {
                Err("Invalid null".to_string())
            }
        }

        fn parse_bool(&mut self) -> Result<JsonValue, String> {
            if self.bytes[self.pos..].starts_with(b"true") {
                self.pos += 4;
                Ok(JsonValue::Bool(true))
            } else if self.bytes[self.pos..].starts_with(b"false") {
                self.pos += 5;
                Ok(JsonValue::Bool(false))
            } else {
                Err("Invalid bool".to_string())
            }
        }

        fn parse_number(&mut self) -> Result<JsonValue, String> {
            let start = self.pos;
            if self.peek() == Some(b'-') {
                self.pos += 1;
            }
            let mut is_float = false;
            while let Some(b) = self.peek() {
                if b.is_ascii_digit() {
                    self.pos += 1;
                } else if matches!(b, b'.' | b'e' | b'E') {
                    is_float = true;
                    self.pos += 1;
                } else if matches!(b, b'+' | b'-') && self.pos > start {
                    let prev = self.bytes[self.pos - 1];
                    if matches!(prev, b'e' | b'E') {
                        self.pos += 1;
                    } else {
                        break;
                    }
                } else {
                    break;
                }
            }
            let s = std::str::from_utf8(&self.bytes[start..self.pos]).map_err(|e| e.to_string())?;
            if !is_float {
                if let Ok(i) = s.parse::<i64>() {
                    return Ok(JsonValue::Int(i));
                }
            }
            let n: f64 = s.parse().map_err(|_| format!("Invalid number: {s}"))?;
            if !n.is_finite() {
                return Err(format!("Non-finite number: {s}"));
            }
            Ok(JsonValue::Float(n))
        }

        fn read_hex4(&mut self) -> Result<u16, String> {
            if self.pos + 4 > self.bytes.len() {
                return Err("Invalid \\u escape".to_string());
            }
            let hex = std::str::from_utf8(&self.bytes[self.pos..self.pos + 4])
                .map_err(|e| e.to_string())?;
            let code = u16::from_str_radix(hex, 16).map_err(|e| e.to_string())?;
            self.pos += 4;
            Ok(code)
        }

        fn parse_string(&mut self) -> Result<String, String> {
            if self.peek() != Some(b'"') {
                return Err("Expected '\"'".to_string());
            }
            self.pos += 1;
            let mut out = String::new();
            while self.pos < self.bytes.len() {
                let b = self.bytes[self.pos];
                self.pos += 1;
                if b == b'"' {
                    return Ok(out);
                }
                if b == b'\\' {
                    if self.pos >= self.bytes.len() {
                        return Err("Unterminated escape".to_string());
                    }
                    let esc = self.bytes[self.pos];
                    self.pos += 1;
                    match esc {
                        b'"' => out.push('"'),
                        b'\\' => out.push('\\'),
                        b'/' => out.push('/'),
                        b'b' => out.push('\x08'),
                        b'f' => out.push('\x0c'),
                        b'n' => out.push('\n'),
                        b'r' => out.push('\r'),
                        b't' => out.push('\t'),
                        b'u' => {
                            let code = self.read_hex4()?;
                            if (0xD800..=0xDBFF).contains(&code) {
                                if self.bytes[self.pos..].starts_with(b"\\u") {
                                    self.pos += 2;
                                    let low = self.read_hex4()?;
                                    if !(0xDC00..=0xDFFF).contains(&low) {
                                        return Err("Invalid UTF-16 surrogate pair".to_string());
                                    }
                                    let combined = 0x10000
                                        + (((code as u32 - 0xD800) << 10)
                                            | (low as u32 - 0xDC00));
                                    let ch = char::from_u32(combined)
                                        .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                    out.push(ch);
                                } else {
                                    return Err("Unpaired high surrogate".to_string());
                                }
                            } else {
                                let ch = char::from_u32(code as u32)
                                    .ok_or_else(|| "Invalid Unicode scalar".to_string())?;
                                out.push(ch);
                            }
                        }
                        _ => return Err("Unsupported escape".to_string()),
                    }
                } else {
                    let start = self.pos - 1;
                    while self.pos < self.bytes.len() && self.bytes[self.pos] >= 0x80 {
                        self.pos += 1;
                    }
                    let slice = std::str::from_utf8(&self.bytes[start..self.pos])
                        .map_err(|e| e.to_string())?;
                    out.push_str(slice);
                }
            }
            Err("Unterminated string".to_string())
        }

        fn parse_array(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut items = Vec::new();
            self.skip_ws();
            if self.peek() == Some(b']') {
                self.pos += 1;
                return Ok(JsonValue::Array(items));
            }
            loop {
                items.push(self.parse_value()?);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b']') => {
                        self.pos += 1;
                        return Ok(JsonValue::Array(items));
                    }
                    _ => return Err("Expected ',' or ']' in array".to_string()),
                }
            }
        }

        fn parse_object(&mut self) -> Result<JsonValue, String> {
            self.pos += 1;
            let mut map = BTreeMap::new();
            self.skip_ws();
            if self.peek() == Some(b'}') {
                self.pos += 1;
                return Ok(JsonValue::Object(map));
            }
            loop {
                self.skip_ws();
                let key = self.parse_string()?;
                self.skip_ws();
                if self.peek() != Some(b':') {
                    return Err("Expected ':' in object".to_string());
                }
                self.pos += 1;
                let val = self.parse_value()?;
                map.insert(key, val);
                self.skip_ws();
                match self.peek() {
                    Some(b',') => self.pos += 1,
                    Some(b'}') => {
                        self.pos += 1;
                        return Ok(JsonValue::Object(map));
                    }
                    _ => return Err("Expected ',' or '}' in object".to_string()),
                }
            }
        }
    }
}

pub fn ok_response(result: JsonValue) -> JsonValue {
    let mut map = BTreeMap::new();
    map.insert("ok".to_string(), JsonValue::Bool(true));
    map.insert("result".to_string(), result);
    JsonValue::Object(map)
}

pub fn err_response(msg: &str) -> JsonValue {
    let mut map = BTreeMap::new();
    map.insert("ok".to_string(), JsonValue::Bool(false));
    map.insert("error".to_string(), JsonValue::Str(msg.to_string()));
    JsonValue::Object(map)
}

#[derive(Debug, Clone)]
struct DagNode {
    kind: String,
    start_epoch: i64,
    end_epoch: Option<i64>,
    owned: bool,
    moved: bool,
}

#[derive(Debug, Clone)]
struct DagEdge {
    from: String,
    to: String,
    borrow: String,
    epoch: i64,
}

fn norm_borrow(raw: &str) -> String {
    match raw.trim().to_ascii_lowercase().as_str() {
        "mut" | "&mut" => "mut".to_string(),
        "move" => "move".to_string(),
        _ => "shared".to_string(),
    }
}

pub fn compile_argument_dag(payload: &BTreeMap<String, JsonValue>) -> JsonValue {
    let current_epoch = payload
        .get("current_epoch")
        .and_then(|v| v.as_i64())
        .unwrap_or(0);

    let mut nodes: BTreeMap<String, DagNode> = BTreeMap::new();
    if let Some(arr) = payload.get("nodes").and_then(|v| v.as_array()) {
        for item in arr {
            if let Some(obj) = item.as_object() {
                let id = obj
                    .get("id")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                if id.is_empty() {
                    continue;
                }
                let kind_raw = obj
                    .get("kind")
                    .and_then(|v| v.as_str())
                    .unwrap_or("premise")
                    .trim()
                    .to_ascii_lowercase();
                let kind = if kind_raw.is_empty() {
                    "premise".to_string()
                } else {
                    kind_raw
                };
                let start_epoch = obj
                    .get("start_epoch")
                    .and_then(|v| v.as_i64())
                    .unwrap_or(0);
                let end_epoch = match obj.get("end_epoch") {
                    Some(JsonValue::Null) | None => None,
                    Some(v) => v.as_i64(),
                };
                let owned = obj
                    .get("owned")
                    .and_then(|v| v.as_bool())
                    .unwrap_or(true);
                let moved = obj
                    .get("moved")
                    .and_then(|v| v.as_bool())
                    .unwrap_or(false);
                nodes.insert(
                    id,
                    DagNode {
                        kind,
                        start_epoch,
                        end_epoch,
                        owned,
                        moved,
                    },
                );
            }
        }
    }

    let mut edges: Vec<DagEdge> = Vec::new();
    if let Some(arr) = payload.get("edges").and_then(|v| v.as_array()) {
        for item in arr {
            if let Some(obj) = item.as_object() {
                let from = obj
                    .get("from")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let to = obj
                    .get("to")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let borrow = obj
                    .get("borrow")
                    .and_then(|v| v.as_str())
                    .map(norm_borrow)
                    .unwrap_or_else(|| "shared".to_string());
                let epoch = match obj.get("epoch") {
                    Some(JsonValue::Null) | None => current_epoch,
                    Some(v) => v.as_i64().unwrap_or(current_epoch),
                };
                edges.push(DagEdge {
                    from,
                    to,
                    borrow,
                    epoch,
                });
            }
        }
    }

    let mut dangling_items: Vec<(String, String, String)> = Vec::new();
    let mut expired_items: Vec<(String, Option<String>, String, i64, Option<i64>, i64)> =
        Vec::new();
    let mut outgoing_from: BTreeSet<String> = BTreeSet::new();

    for (id, node) in &nodes {
        if let Some(end) = node.end_epoch {
            if node.start_epoch > end {
                expired_items.push((
                    id.clone(),
                    None,
                    "start_epoch_exceeds_end_epoch".to_string(),
                    node.start_epoch,
                    Some(end),
                    current_epoch,
                ));
            }
        }
    }

    // Track per-source edges for move/borrow checking
    let mut edges_by_from: BTreeMap<String, Vec<DagEdge>> = BTreeMap::new();
    let mut borrow_counts: BTreeMap<(String, i64), (i64, i64)> = BTreeMap::new();

    for edge in &edges {
        let from_exists = nodes.contains_key(&edge.from);
        let to_exists = nodes.contains_key(&edge.to);
        if !from_exists {
            dangling_items.push((
                edge.from.clone(),
                edge.to.clone(),
                "missing_source_node".to_string(),
            ));
        }
        if !to_exists {
            dangling_items.push((
                edge.from.clone(),
                edge.to.clone(),
                "missing_target_node".to_string(),
            ));
        }
        if let Some(src) = nodes.get(&edge.from) {
            outgoing_from.insert(edge.from.clone());
            if !src.owned || src.moved {
                dangling_items.push((
                    edge.from.clone(),
                    edge.to.clone(),
                    "use_after_move_or_unowned".to_string(),
                ));
            }
            if edge.epoch < src.start_epoch {
                expired_items.push((
                    edge.from.clone(),
                    Some(format!("{}->{}", edge.from, edge.to)),
                    "borrowed_before_start_epoch".to_string(),
                    src.start_epoch,
                    src.end_epoch,
                    edge.epoch,
                ));
            }
            if let Some(end) = src.end_epoch {
                if edge.epoch > end {
                    expired_items.push((
                        edge.from.clone(),
                        Some(format!("{}->{}", edge.from, edge.to)),
                        "expired_evidence_lifetime".to_string(),
                        src.start_epoch,
                        Some(end),
                        edge.epoch,
                    ));
                }
            }
            edges_by_from
                .entry(edge.from.clone())
                .or_default()
                .push(edge.clone());
            if edge.borrow == "mut" {
                let entry = borrow_counts
                    .entry((edge.from.clone(), edge.epoch))
                    .or_insert((0, 0));
                entry.0 += 1;
            } else if edge.borrow == "shared" {
                let entry = borrow_counts
                    .entry((edge.from.clone(), edge.epoch))
                    .or_insert((0, 0));
                entry.1 += 1;
            }
        }
    }

    for (from_id, mut list) in edges_by_from {
        list.sort_by(|a, b| a.epoch.cmp(&b.epoch).then_with(|| a.to.cmp(&b.to)));
        let move_indices: Vec<usize> = list
            .iter()
            .enumerate()
            .filter(|(_, e)| e.borrow == "move")
            .map(|(i, _)| i)
            .collect();
        if let Some(&first_idx) = move_indices.first() {
            let first_epoch = list[first_idx].epoch;
            for (idx, e) in list.iter().enumerate() {
                if idx == first_idx {
                    continue;
                }
                if e.borrow == "move" {
                    dangling_items.push((
                        from_id.clone(),
                        e.to.clone(),
                        "double_move".to_string(),
                    ));
                } else if e.epoch >= first_epoch {
                    dangling_items.push((
                        from_id.clone(),
                        e.to.clone(),
                        "borrow_after_move".to_string(),
                    ));
                }
            }
        }
    }

    for (id, node) in &nodes {
        if node.kind != "axiom" && outgoing_from.contains(id) {
            if let Some(end) = node.end_epoch {
                if current_epoch > end {
                    expired_items.push((
                        id.clone(),
                        None,
                        "stale_premise_at_current_epoch".to_string(),
                        node.start_epoch,
                        Some(end),
                        current_epoch,
                    ));
                }
            }
        }
    }

    let mut borrow_conflicts_vec: Vec<(String, i64, i64, i64)> = Vec::new();
    for ((node_id, epoch), (mut_c, shared_c)) in borrow_counts {
        if mut_c > 1 || (mut_c >= 1 && shared_c >= 1) {
            borrow_conflicts_vec.push((node_id, epoch, mut_c, shared_c));
        }
    }

    // Build adjacency list for valid edges
    let mut adj: BTreeMap<String, BTreeSet<String>> = BTreeMap::new();
    for id in nodes.keys() {
        adj.insert(id.clone(), BTreeSet::new());
    }
    for edge in &edges {
        if nodes.contains_key(&edge.from) && nodes.contains_key(&edge.to) {
            if let Some(s) = adj.get_mut(&edge.from) {
                s.insert(edge.to.clone());
            }
        }
    }

    // Reachability from axioms
    let mut reachable: BTreeSet<String> = BTreeSet::new();
    let mut queue: VecDeque<String> = VecDeque::new();
    for (id, node) in &nodes {
        if node.kind == "axiom" {
            reachable.insert(id.clone());
            queue.push_back(id.clone());
        }
    }
    while let Some(curr) = queue.pop_front() {
        if let Some(neighbors) = adj.get(&curr) {
            for nxt in neighbors {
                if reachable.insert(nxt.clone()) {
                    queue.push_back(nxt.clone());
                }
            }
        }
    }

    let mut orphan_claims: Vec<String> = nodes
        .iter()
        .filter(|(id, n)| n.kind == "claim" && !reachable.contains(*id))
        .map(|(id, _)| id.clone())
        .collect();
    orphan_claims.sort();

    // Cycle detection via 3-color DFS
    let mut color: BTreeMap<String, u8> = BTreeMap::new();
    let mut stack: Vec<String> = Vec::new();
    let mut cycle_set: BTreeSet<Vec<String>> = BTreeSet::new();

    #[allow(clippy::too_many_arguments)]
    fn dfs_cycles(
        u: &str,
        adj: &BTreeMap<String, BTreeSet<String>>,
        color: &mut BTreeMap<String, u8>,
        stack: &mut Vec<String>,
        cycle_set: &mut BTreeSet<Vec<String>>,
    ) {
        color.insert(u.to_string(), 1);
        stack.push(u.to_string());
        if let Some(neighbors) = adj.get(u) {
            for v in neighbors {
                let c = *color.get(v).unwrap_or(&0);
                if c == 0 {
                    dfs_cycles(v, adj, color, stack, cycle_set);
                } else if c == 1 {
                    if let Some(pos) = stack.iter().position(|x| x == v) {
                        let raw_cycle = &stack[pos..];
                        if !raw_cycle.is_empty() {
                            let min_pos = raw_cycle
                                .iter()
                                .enumerate()
                                .min_by(|a, b| a.1.cmp(b.1))
                                .map(|(i, _)| i)
                                .unwrap_or(0);
                            let mut norm: Vec<String> = Vec::with_capacity(raw_cycle.len());
                            norm.extend_from_slice(&raw_cycle[min_pos..]);
                            norm.extend_from_slice(&raw_cycle[..min_pos]);
                            cycle_set.insert(norm);
                        }
                    }
                }
            }
        }
        stack.pop();
        color.insert(u.to_string(), 2);
    }

    let node_ids: Vec<String> = nodes.keys().cloned().collect();
    for id in &node_ids {
        if *color.get(id).unwrap_or(&0) == 0 {
            dfs_cycles(id, &adj, &mut color, &mut stack, &mut cycle_set);
        }
    }

    dangling_items.sort();
    expired_items.sort();
    borrow_conflicts_vec.sort();

    let dangling_json: Vec<JsonValue> = dangling_items
        .iter()
        .map(|(f, t, r)| {
            let mut m = BTreeMap::new();
            m.insert("from".to_string(), JsonValue::Str(f.clone()));
            m.insert("to".to_string(), JsonValue::Str(t.clone()));
            m.insert("reason".to_string(), JsonValue::Str(r.clone()));
            JsonValue::Object(m)
        })
        .collect();

    let expired_json: Vec<JsonValue> = expired_items
        .iter()
        .map(|(node, edge, reason, s, e, ep)| {
            let mut m = BTreeMap::new();
            m.insert("node".to_string(), JsonValue::Str(node.clone()));
            m.insert(
                "edge".to_string(),
                match edge {
                    Some(es) => JsonValue::Str(es.clone()),
                    None => JsonValue::Null,
                },
            );
            m.insert("reason".to_string(), JsonValue::Str(reason.clone()));
            m.insert("start_epoch".to_string(), JsonValue::Int(*s));
            m.insert(
                "end_epoch".to_string(),
                match e {
                    Some(ev) => JsonValue::Int(*ev),
                    None => JsonValue::Null,
                },
            );
            m.insert("epoch".to_string(), JsonValue::Int(*ep));
            JsonValue::Object(m)
        })
        .collect();

    let borrow_json: Vec<JsonValue> = borrow_conflicts_vec
        .iter()
        .map(|(n, ep, mc, sc)| {
            let mut m = BTreeMap::new();
            m.insert("node".to_string(), JsonValue::Str(n.clone()));
            m.insert("epoch".to_string(), JsonValue::Int(*ep));
            m.insert("mut_count".to_string(), JsonValue::Int(*mc));
            m.insert("shared_count".to_string(), JsonValue::Int(*sc));
            m.insert(
                "reason".to_string(),
                JsonValue::Str("mutable_aliasing_conflict".to_string()),
            );
            JsonValue::Object(m)
        })
        .collect();

    let orphan_json: Vec<JsonValue> = orphan_claims
        .iter()
        .map(|id| JsonValue::Str(id.clone()))
        .collect();

    let cycles_json: Vec<JsonValue> = cycle_set
        .iter()
        .map(|cyc| JsonValue::Array(cyc.iter().map(|s| JsonValue::Str(s.clone())).collect()))
        .collect();

    let error_count = dangling_json.len()
        + expired_json.len()
        + orphan_json.len()
        + cycles_json.len()
        + borrow_json.len();
    let ok = error_count == 0;

    let mut out = BTreeMap::new();
    out.insert("ok".to_string(), JsonValue::Bool(ok));
    out.insert("sound".to_string(), JsonValue::Bool(ok));
    out.insert("current_epoch".to_string(), JsonValue::Int(current_epoch));
    out.insert("node_count".to_string(), JsonValue::Int(nodes.len() as i64));
    out.insert("edge_count".to_string(), JsonValue::Int(edges.len() as i64));
    out.insert(
        "dangling_premises".to_string(),
        JsonValue::Array(dangling_json),
    );
    out.insert(
        "expired_lifetimes".to_string(),
        JsonValue::Array(expired_json),
    );
    out.insert("orphan_claims".to_string(), JsonValue::Array(orphan_json));
    out.insert("cycles".to_string(), JsonValue::Array(cycles_json));
    out.insert(
        "borrow_conflicts".to_string(),
        JsonValue::Array(borrow_json),
    );
    out.insert("error_count".to_string(), JsonValue::Int(error_count as i64));
    JsonValue::Object(out)
}

#[derive(Debug, Clone)]
struct ProposalEntry {
    id: String,
    resource: String,
    mode: String,
    decision: String,
    supersedes: BTreeSet<String>,
}

#[derive(Debug, Clone)]
struct LedgerEntry {
    id: String,
    resource: String,
    mode: String,
    decision: String,
}

fn norm_mode(raw: &str) -> String {
    match raw.trim().to_ascii_lowercase().as_str() {
        "mut" | "&mut" | "exclusive" => "mut".to_string(),
        _ => "shared".to_string(),
    }
}

pub fn check_precedent_aliasing(payload: &BTreeMap<String, JsonValue>) -> JsonValue {
    let mut proposals: Vec<ProposalEntry> = Vec::new();
    if let Some(arr) = payload.get("proposals").and_then(|v| v.as_array()) {
        for item in arr {
            if let Some(obj) = item.as_object() {
                let id = obj
                    .get("id")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let resource = obj
                    .get("resource")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let mode = obj
                    .get("mode")
                    .and_then(|v| v.as_str())
                    .map(norm_mode)
                    .unwrap_or_else(|| "shared".to_string());
                let decision = obj
                    .get("decision")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let mut supersedes = BTreeSet::new();
                if let Some(sup_arr) = obj.get("supersedes").and_then(|v| v.as_array()) {
                    for s in sup_arr {
                        if let Some(ss) = s.as_str() {
                            supersedes.insert(ss.trim().to_string());
                        }
                    }
                }
                proposals.push(ProposalEntry {
                    id,
                    resource,
                    mode,
                    decision,
                    supersedes,
                });
            }
        }
    }

    let mut active_ledger: Vec<LedgerEntry> = Vec::new();
    if let Some(arr) = payload.get("ledger").and_then(|v| v.as_array()) {
        for item in arr {
            if let Some(obj) = item.as_object() {
                let status = obj
                    .get("status")
                    .and_then(|v| v.as_str())
                    .unwrap_or("accepted")
                    .trim()
                    .to_ascii_lowercase();
                if status != "accepted" {
                    continue;
                }
                let id = obj
                    .get("id")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let resource = obj
                    .get("resource")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let mode = obj
                    .get("mode")
                    .and_then(|v| v.as_str())
                    .map(norm_mode)
                    .unwrap_or_else(|| "shared".to_string());
                let decision = obj
                    .get("decision")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                active_ledger.push(LedgerEntry {
                    id,
                    resource,
                    mode,
                    decision,
                });
            }
        }
    }

    let mut aliasing: Vec<(String, String, String, String, String, String)> = Vec::new();
    let mut contradictions: Vec<(String, String, String, String, String, String)> = Vec::new();

    for p in &proposals {
        for l in &active_ledger {
            if p.resource == l.resource && !p.supersedes.contains(&l.id) {
                if p.mode == "mut" || l.mode == "mut" {
                    aliasing.push((
                        p.id.clone(),
                        l.id.clone(),
                        p.resource.clone(),
                        p.mode.clone(),
                        l.mode.clone(),
                        "ledger".to_string(),
                    ));
                }
                if p.decision != l.decision {
                    contradictions.push((
                        p.id.clone(),
                        l.id.clone(),
                        p.resource.clone(),
                        p.decision.clone(),
                        l.decision.clone(),
                        "ledger".to_string(),
                    ));
                }
            }
        }
    }

    for i in 0..proposals.len() {
        for j in (i + 1)..proposals.len() {
            let p1 = &proposals[i];
            let p2 = &proposals[j];
            if p1.resource == p2.resource {
                if p1.mode == "mut" || p2.mode == "mut" {
                    aliasing.push((
                        p1.id.clone(),
                        p2.id.clone(),
                        p1.resource.clone(),
                        p1.mode.clone(),
                        p2.mode.clone(),
                        "batch".to_string(),
                    ));
                }
                if p1.decision != p2.decision {
                    contradictions.push((
                        p1.id.clone(),
                        p2.id.clone(),
                        p1.resource.clone(),
                        p1.decision.clone(),
                        p2.decision.clone(),
                        "batch".to_string(),
                    ));
                }
            }
        }
    }

    aliasing.sort();
    contradictions.sort();

    let aliasing_json: Vec<JsonValue> = aliasing
        .iter()
        .map(|(pid, aid, res, pm, am, sc)| {
            let mut m = BTreeMap::new();
            m.insert("proposal_id".to_string(), JsonValue::Str(pid.clone()));
            m.insert("against_id".to_string(), JsonValue::Str(aid.clone()));
            m.insert("resource".to_string(), JsonValue::Str(res.clone()));
            m.insert("proposal_mode".to_string(), JsonValue::Str(pm.clone()));
            m.insert("against_mode".to_string(), JsonValue::Str(am.clone()));
            m.insert("scope".to_string(), JsonValue::Str(sc.clone()));
            JsonValue::Object(m)
        })
        .collect();

    let contradictions_json: Vec<JsonValue> = contradictions
        .iter()
        .map(|(pid, aid, res, pd, ad, sc)| {
            let mut m = BTreeMap::new();
            m.insert("proposal_id".to_string(), JsonValue::Str(pid.clone()));
            m.insert("against_id".to_string(), JsonValue::Str(aid.clone()));
            m.insert("resource".to_string(), JsonValue::Str(res.clone()));
            m.insert("proposal_decision".to_string(), JsonValue::Str(pd.clone()));
            m.insert("against_decision".to_string(), JsonValue::Str(ad.clone()));
            m.insert("scope".to_string(), JsonValue::Str(sc.clone()));
            JsonValue::Object(m)
        })
        .collect();

    let conflict_count = aliasing_json.len() + contradictions_json.len();
    let ok = conflict_count == 0;

    let mut out = BTreeMap::new();
    out.insert("ok".to_string(), JsonValue::Bool(ok));
    out.insert(
        "proposal_count".to_string(),
        JsonValue::Int(proposals.len() as i64),
    );
    out.insert(
        "active_ledger_count".to_string(),
        JsonValue::Int(active_ledger.len() as i64),
    );
    out.insert(
        "aliasing_conflicts".to_string(),
        JsonValue::Array(aliasing_json),
    );
    out.insert(
        "contradictions".to_string(),
        JsonValue::Array(contradictions_json),
    );
    out.insert(
        "conflict_count".to_string(),
        JsonValue::Int(conflict_count as i64),
    );
    JsonValue::Object(out)
}

fn lookup_field<'a>(obj: &'a BTreeMap<String, JsonValue>, field: &str) -> Option<&'a JsonValue> {
    let mut parts = field.split('.');
    let first = parts.next()?;
    let mut curr = obj.get(first)?;
    for part in parts {
        curr = curr.as_object()?.get(part)?;
    }
    Some(curr)
}

fn json_eq(a: &JsonValue, b: &JsonValue) -> bool {
    match (a, b) {
        (JsonValue::Null, JsonValue::Null) => true,
        (JsonValue::Bool(x), JsonValue::Bool(y)) => x == y,
        (JsonValue::Int(x), JsonValue::Int(y)) => x == y,
        (JsonValue::Float(x), JsonValue::Float(y)) => x == y,
        (JsonValue::Int(x), JsonValue::Float(y)) => (*x as f64) == *y,
        (JsonValue::Float(x), JsonValue::Int(y)) => *x == (*y as f64),
        (JsonValue::Str(x), JsonValue::Str(y)) => x == y,
        (JsonValue::Array(x), JsonValue::Array(y)) => {
            x.len() == y.len() && x.iter().zip(y.iter()).all(|(l, r)| json_eq(l, r))
        }
        (JsonValue::Object(x), JsonValue::Object(y)) => {
            x.len() == y.len()
                && x.iter()
                    .all(|(k, v)| y.get(k).is_some_and(|yv| json_eq(v, yv)))
        }
        _ => false,
    }
}

fn eval_invariant_rule(
    proposal: &BTreeMap<String, JsonValue>,
    field: &str,
    op: &str,
    expected: Option<&JsonValue>,
) -> bool {
    let found = lookup_field(proposal, field);
    match op {
        "required" => match found {
            None | Some(JsonValue::Null) => false,
            Some(JsonValue::Str(s)) => !s.is_empty(),
            Some(JsonValue::Array(a)) => !a.is_empty(),
            Some(JsonValue::Object(o)) => !o.is_empty(),
            Some(_) => true,
        },
        "eq" => match (found, expected) {
            (Some(v), Some(e)) => json_eq(v, e),
            _ => false,
        },
        "ne" => match (found, expected) {
            (None, _) => true,
            (Some(v), Some(e)) => !json_eq(v, e),
            _ => true,
        },
        "gt" | "gte" | "lt" | "lte" => {
            let Some(v) = found.and_then(|x| x.as_f64()) else {
                return false;
            };
            let Some(e) = expected.and_then(|x| x.as_f64()) else {
                return false;
            };
            match op {
                "gt" => v > e,
                "gte" => v >= e,
                "lt" => v < e,
                "lte" => v <= e,
                _ => false,
            }
        }
        "in" => {
            let Some(v) = found else {
                return false;
            };
            let Some(arr) = expected.and_then(|x| x.as_array()) else {
                return false;
            };
            arr.iter().any(|item| json_eq(v, item))
        }
        "not_in" => {
            let Some(v) = found else {
                return true;
            };
            let Some(arr) = expected.and_then(|x| x.as_array()) else {
                return false;
            };
            !arr.iter().any(|item| json_eq(v, item))
        }
        "contains" => {
            let Some(v) = found else {
                return false;
            };
            let Some(e) = expected else {
                return false;
            };
            match v {
                JsonValue::Array(arr) => arr.iter().any(|item| json_eq(item, e)),
                JsonValue::Str(s) => match e.as_str() {
                    Some(sub) => s.contains(sub),
                    None => false,
                },
                _ => false,
            }
        }
        "min_len" => {
            let Some(e) = expected.and_then(|x| x.as_i64()) else {
                return false;
            };
            let len = match found {
                Some(JsonValue::Str(s)) => s.chars().count() as i64,
                Some(JsonValue::Array(a)) => a.len() as i64,
                Some(JsonValue::Object(o)) => o.len() as i64,
                _ => return false,
            };
            len >= e
        }
        "max_len" => {
            let Some(e) = expected.and_then(|x| x.as_i64()) else {
                return false;
            };
            let len = match found {
                None => return true,
                Some(JsonValue::Str(s)) => s.chars().count() as i64,
                Some(JsonValue::Array(a)) => a.len() as i64,
                Some(JsonValue::Object(o)) => o.len() as i64,
                _ => return false,
            };
            len <= e
        }
        _ => false,
    }
}

pub fn evaluate_veto_invariants(payload: &BTreeMap<String, JsonValue>) -> JsonValue {
    let empty_map = BTreeMap::new();
    let proposal = payload
        .get("proposal")
        .and_then(|v| v.as_object())
        .unwrap_or(&empty_map);

    let mut rules: Vec<(String, String, String, String, String, Option<JsonValue>)> = Vec::new();
    if let Some(arr) = payload.get("invariants").and_then(|v| v.as_array()) {
        for item in arr {
            if let Some(obj) = item.as_object() {
                let id = obj
                    .get("id")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let field = obj
                    .get("field")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let op = obj
                    .get("op")
                    .and_then(|v| v.as_str())
                    .unwrap_or("required")
                    .trim()
                    .to_ascii_lowercase();
                let sev_raw = obj
                    .get("severity")
                    .and_then(|v| v.as_str())
                    .unwrap_or("veto")
                    .trim()
                    .to_ascii_lowercase();
                let severity = if sev_raw == "warn" {
                    "warn".to_string()
                } else {
                    "veto".to_string()
                };
                let message = obj
                    .get("message")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .to_string();
                let expected = obj.get("value").cloned();
                rules.push((id, field, op, severity, message, expected));
            }
        }
    }

    rules.sort_by(|a, b| a.0.cmp(&b.0).then_with(|| a.1.cmp(&b.1)).then_with(|| a.2.cmp(&b.2)));

    let mut vetoes: Vec<JsonValue> = Vec::new();
    let mut warnings: Vec<JsonValue> = Vec::new();
    let mut passed_count: i64 = 0;

    for (id, field, op, severity, message, expected) in &rules {
        if eval_invariant_rule(proposal, field, op, expected.as_ref()) {
            passed_count += 1;
        } else {
            let reason = if message.is_empty() {
                format!("Invariant '{id}' failed: {field} {op}")
            } else {
                message.clone()
            };
            let mut m = BTreeMap::new();
            m.insert("id".to_string(), JsonValue::Str(id.clone()));
            m.insert("field".to_string(), JsonValue::Str(field.clone()));
            m.insert("op".to_string(), JsonValue::Str(op.clone()));
            m.insert("reason".to_string(), JsonValue::Str(reason));
            if severity == "warn" {
                warnings.push(JsonValue::Object(m));
            } else {
                vetoes.push(JsonValue::Object(m));
            }
        }
    }

    let vetoed = !vetoes.is_empty();
    let mut out = BTreeMap::new();
    out.insert("ok".to_string(), JsonValue::Bool(!vetoed));
    out.insert("vetoed".to_string(), JsonValue::Bool(vetoed));
    out.insert(
        "checked_count".to_string(),
        JsonValue::Int(rules.len() as i64),
    );
    out.insert("passed_count".to_string(), JsonValue::Int(passed_count));
    out.insert(
        "veto_count".to_string(),
        JsonValue::Int(vetoes.len() as i64),
    );
    out.insert(
        "warning_count".to_string(),
        JsonValue::Int(warnings.len() as i64),
    );
    out.insert("vetoes".to_string(), JsonValue::Array(vetoes));
    out.insert("warnings".to_string(), JsonValue::Array(warnings));
    JsonValue::Object(out)
}

pub fn dispatch_request(req: &JsonValue) -> JsonValue {
    let Some(obj) = req.as_object() else {
        return err_response("Request must be a JSON object");
    };
    let Some(op) = obj.get("op").and_then(|v| v.as_str()) else {
        return err_response("Missing 'op' field");
    };
    let empty = BTreeMap::new();
    let payload = obj
        .get("payload")
        .and_then(|v| v.as_object())
        .unwrap_or(&empty);

    match op {
        "ping" => {
            let mut m = BTreeMap::new();
            m.insert("pong".to_string(), JsonValue::Bool(true));
            m.insert("forbid_unsafe".to_string(), JsonValue::Bool(true));
            m.insert(
                "version".to_string(),
                JsonValue::Str(env!("CARGO_PKG_VERSION").to_string()),
            );
            ok_response(JsonValue::Object(m))
        }
        "compile_argument_dag" => ok_response(compile_argument_dag(payload)),
        "check_precedent_aliasing" => ok_response(check_precedent_aliasing(payload)),
        "evaluate_veto_invariants" => ok_response(evaluate_veto_invariants(payload)),
        _ => err_response(&format!("Unknown op '{op}'")),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_compile_dag_clean_and_errors() {
        let raw = r#"{"op":"compile_argument_dag","payload":{"current_epoch":5,"nodes":[{"id":"ax1","kind":"axiom","start_epoch":0,"end_epoch":null},{"id":"p1","kind":"premise","start_epoch":0,"end_epoch":10},{"id":"c1","kind":"claim","start_epoch":0,"end_epoch":null}],"edges":[{"from":"ax1","to":"p1","borrow":"shared","epoch":5},{"from":"p1","to":"c1","borrow":"shared","epoch":5}]}}"#;
        let req = json::parse_json(raw).expect("valid json");
        let resp = dispatch_request(&req);
        let res = resp.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res.get("ok").unwrap().as_bool(), Some(true));
        assert_eq!(res.get("error_count").unwrap().as_i64(), Some(0));
    }

    #[test]
    fn test_aliasing_and_veto() {
        let raw_alias = r#"{"op":"check_precedent_aliasing","payload":{"proposals":[{"id":"adr-2","resource":"db.primary","mode":"mut","decision":"use_postgres"}],"ledger":[{"id":"adr-1","resource":"db.primary","mode":"shared","decision":"use_sqlite","status":"accepted"}]}}"#;
        let req_alias = json::parse_json(raw_alias).expect("valid json");
        let resp_alias = dispatch_request(&req_alias);
        let res_alias = resp_alias.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res_alias.get("ok").unwrap().as_bool(), Some(false));
        assert_eq!(res_alias.get("conflict_count").unwrap().as_i64(), Some(2));

        let raw_veto = r#"{"op":"evaluate_veto_invariants","payload":{"proposal":{"id":"p1","blast_radius":2},"invariants":[{"id":"v1","field":"rollback_plan","op":"required","severity":"veto"},{"id":"v2","field":"blast_radius","op":"lte","value":5,"severity":"veto"}]}}"#;
        let req_veto = json::parse_json(raw_veto).expect("valid json");
        let resp_veto = dispatch_request(&req_veto);
        let res_veto = resp_veto.as_object().unwrap().get("result").unwrap().as_object().unwrap();
        assert_eq!(res_veto.get("vetoed").unwrap().as_bool(), Some(true));
        assert_eq!(res_veto.get("veto_count").unwrap().as_i64(), Some(1));
    }
}
