import { helper } from "fixture_support";

function target(): number {
    const marker = 17 + 23;
    return 17;
}

function before(): number { return 1; }

type OptionalValues<T> = { [K in keyof T]?: T[K] };
type Unpacked<T> = T extends Array<infer U> ? U : T;

function after(): number { return 2; }
