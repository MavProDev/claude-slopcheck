package queue

// memStore is a Store without a file, for testing the rules on their own.
type memStore struct {
	data *Data
}

func newMemStore() *memStore {
	return &memStore{data: &Data{NextID: 1}}
}

func (m *memStore) Lock() (func(), error) {
	return func() {}, nil
}

func (m *memStore) Load() (*Data, error) {
	return m.data, nil
}

func (m *memStore) Save(data *Data) error {
	m.data = data
	return nil
}
